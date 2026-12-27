"""Security, signed HttpOnly sessions, ownership authorization, CSRF origin checks,
admin RBAC, and sliding-window rate limiting for HARVESTIQ.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
import threading
from collections import defaultdict, deque
from datetime import datetime, timezone
from typing import Any, Deque, Dict, Optional, Tuple

from fastapi import HTTPException, Request, Response
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import AuditLog

SESSION_COOKIE_NAME = "hiq_session"
SESSION_TTL_SECONDS = 60 * 60 * 24 * 7  # 7 days

# Ephemeral per-process fallback signing key only when SESSION_SECRET env var is unset
_PROCESS_FALLBACK_SECRET = secrets.token_hex(32)

_rate_lock = threading.Lock()
_rate_buckets: Dict[str, Deque[float]] = defaultdict(deque)


def _signing_secret() -> bytes:
    settings = get_settings()
    raw = (settings.session_secret or "").strip()
    if len(raw) >= 16:
        return raw.encode("utf-8")
    return _PROCESS_FALLBACK_SECRET.encode("utf-8")


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(text: str) -> bytes:
    pad = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + pad)


def create_session_token(session_id: Optional[str] = None, ttl_seconds: int = SESSION_TTL_SECONDS) -> Tuple[str, str, int]:
    """Create a signed HMAC-SHA256 session token (never embeds secrets or PII)."""
    sid = session_id or f"sess_{secrets.token_hex(12)}"
    exp = int(time.time()) + ttl_seconds
    payload = json.dumps({"sid": sid, "exp": exp, "iat": int(time.time())}, separators=(",", ":")).encode("utf-8")
    p_b64 = _b64url_encode(payload)
    sig = hmac.new(_signing_secret(), p_b64.encode("ascii"), hashlib.sha256).digest()
    token = f"{p_b64}.{_b64url_encode(sig)}"
    return sid, token, exp


def verify_session_token(token: str) -> Tuple[Optional[str], Optional[str]]:
    """Verify HMAC signature and expiry. Returns (session_id, error_reason)."""
    if not token or "." not in token:
        return None, "malformed_token"
    parts = token.split(".")
    if len(parts) != 2:
        return None, "malformed_token"
    p_b64, s_b64 = parts
    expected_sig = _b64url_encode(hmac.new(_signing_secret(), p_b64.encode("ascii"), hashlib.sha256).digest())
    if not hmac.compare_digest(s_b64, expected_sig):
        return None, "invalid_signature"
    try:
        payload = json.loads(_b64url_decode(p_b64).decode("utf-8"))
    except Exception:
        return None, "invalid_payload"
    exp = int(payload.get("exp") or 0)
    if exp < int(time.time()):
        return None, "expired_session"
    sid = str(payload.get("sid") or "")
    if not sid.startswith("sess_"):
        return None, "invalid_session_id"
    return sid, None


def attach_session_cookie(response: Response, token: str) -> None:
    settings = get_settings()
    is_prod = settings.environment == "production"
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        max_age=SESSION_TTL_SECONDS,
        httponly=True,
        samesite="lax",
        secure=is_prod,
        path="/",
    )


def get_optional_session(request: Request) -> Tuple[Optional[str], Optional[str]]:
    token = request.cookies.get(SESSION_COOKIE_NAME)
    if not token:
        return None, "missing_session"
    return verify_session_token(token)


def require_session(request: Request) -> str:
    """Require a valid, unexpired signed HttpOnly session cookie."""
    sid, err = get_optional_session(request)
    if not sid:
        detail = {
            "expired_session": "Session expired. Please request a fresh session.",
            "invalid_signature": "Invalid session signature.",
            "missing_session": "Authentication required. Call GET /api/auth/session first.",
        }.get(err or "", "Invalid session credentials.")
        raise HTTPException(status_code=401, detail=detail)
    return sid


def is_admin_authorized(request: Request) -> bool:
    settings = get_settings()
    configured = (settings.admin_api_key or "").strip()
    if len(configured) < 12:
        return False
    supplied = (request.headers.get("X-Admin-Token") or "").strip()
    if not supplied:
        return False
    return hmac.compare_digest(supplied, configured)


def require_admin(request: Request) -> str:
    """Require valid backend-configured ADMIN_API_KEY via X-Admin-Token header."""
    settings = get_settings()
    if len((settings.admin_api_key or "").strip()) < 12:
        raise HTTPException(
            status_code=403,
            detail="Admin endpoint locked: ADMIN_API_KEY is not configured on the server.",
        )
    if not is_admin_authorized(request):
        raise HTTPException(status_code=401, detail="Invalid or missing X-Admin-Token header.")
    return "admin"


def verify_origin_if_cookie(request: Request) -> None:
    """CSRF Origin defense for state-changing requests authenticated by cookies."""
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return
    origin = request.headers.get("origin")
    if not origin:
        # Non-browser API clients (curl/pytest) do not send Origin; rely on session/token checks.
        return
    settings = get_settings()
    host = request.headers.get("host", "")
    allowed = set(settings.cors_origin_list)
    if host:
        allowed.add(f"https://{host}")
        allowed.add(f"http://{host}")
    if origin.rstrip("/") not in {o.rstrip("/") for o in allowed}:
        raise HTTPException(status_code=403, detail=f"Cross-origin write blocked for origin '{origin}'.")


def check_rate_limit(request: Request, bucket: str = "default", limit_per_minute: Optional[int] = None) -> None:
    settings = get_settings()
    limit = limit_per_minute or settings.max_requests_per_minute
    client_ip = request.client.host if request.client else "unknown"
    key = f"{bucket}:{client_ip}"
    now = time.time()
    window = 60.0
    with _rate_lock:
        dq = _rate_buckets[key]
        while dq and now - dq[0] > window:
            dq.popleft()
        if len(dq) >= limit:
            raise HTTPException(status_code=429, detail="Rate limit exceeded. Please retry shortly.")
        dq.append(now)


def record_audit_log(
    db: Session,
    action: str,
    actor: str,
    resource_type: str,
    resource_id: str,
    outcome: str,
    request: Optional[Request] = None,
    details: Optional[Dict[str, Any]] = None,
) -> None:
    """Persist structured security/decision audit event (never stores secrets/tokens)."""
    try:
        db.add(
            AuditLog(
                action=action,
                actor=actor[:120],
                resource_type=resource_type[:60],
                resource_id=resource_id[:100],
                outcome=outcome[:30],
                ip_address=(request.client.host if (request and request.client) else "local")[:64],
                details_json=details or {},
                created_at=datetime.now(timezone.utc),
            )
        )
        db.commit()
    except Exception:
        db.rollback()
