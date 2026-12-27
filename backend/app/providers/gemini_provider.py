"""Backend-only Google Gemini AI provider using the official `google-genai` SDK.

Strictly protects GEMINI_API_KEY on the backend, handles quota/rate/auth failures
cleanly, and gracefully reports when running in deterministic fallback mode.
"""
from __future__ import annotations

import json
from typing import Any, Dict, Optional

from app.config import get_settings


class GeminiProvider:
    def __init__(self) -> None:
        self.last_error: Optional[str] = None

    def get_status(self) -> Dict[str, Any]:
        settings = get_settings()
        instructions = [
            "1. Create or open a Google AI Studio account at https://aistudio.google.com/apikey",
            "2. Generate a GEMINI_API_KEY (subject to Google account quota/tier limits).",
            "3. Copy .env.example to .env in the project root and set GEMINI_API_KEY=your_key.",
            "4. Optionally set GEMINI_MODEL (default: gemini-2.5-flash). Restart or hit /api/ai/reload.",
        ]
        return {
            "gemini_configured": settings.gemini_configured,
            "model": settings.clean_gemini_model,
            "active_mode": "gemini_live" if settings.gemini_configured else "deterministic_demo",
            "data_mode": settings.clean_data_mode,
            "datagovin_configured": settings.datagovin_configured,
            "setup_instructions": instructions,
            "last_error": self.last_error,
        }

    def generate_strategy_narrative(
        self,
        structured_context: Dict[str, Any],
        language: str = "en",
    ) -> Optional[Dict[str, Any]]:
        """Generate structured qualitative explanation for the Selling Strategy Agent.

        NEVER asks Gemini to invent numbers — all financial values come deterministically
        from `financial_engine.py` and are passed in as read-only facts.
        Returns None cleanly if unconfigured or on any API/quota error.
        """
        settings = get_settings()
        if not settings.gemini_configured:
            return None

        lang_instruction = (
            "Respond strictly in clear, farmer-friendly Hindi (Devanagari script) for text fields."
            if language == "hi"
            else "Respond strictly in clear, farmer-friendly English."
        )

        prompt = (
            "You are Agent 06 (Selling Strategy Agent) of HARVESTIQ, an agricultural market intelligence platform.\n"
            "Use ONLY the verified deterministic numbers in CONTEXT below. DO NOT invent prices, costs, profits, or guarantees.\n"
            "Always distinguish projected returns from guaranteed realized profits.\n"
            f"{lang_instruction}\n\n"
            "Return ONLY a valid JSON object with keys:\n"
            "  headline (string, <= 12 words),\n"
            "  explanation (string, 2-3 clear sentences explaining why the top strategy fits given returns, costs, and risk),\n"
            "  key_decision_factors (list of 3-4 concise strings referencing the exact INR figures),\n"
            "  farmer_action_checklist (list of 3 concise real-world verification steps before selling),\n"
            "  risk_summary (string, 1-2 sentences).\n\n"
            f"CONTEXT:\n{json.dumps(structured_context, ensure_ascii=False)}"
        )

        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=settings.gemini_api_key)
            response = client.models.generate_content(
                model=settings.gemini_model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.2,
                    response_mime_type="application/json",
                ),
            )
            text = (response.text or "").strip()
            parsed = json.loads(text)
            if isinstance(parsed, dict) and "explanation" in parsed:
                self.last_error = None
                return parsed
            self.last_error = "Gemini returned an unexpected JSON structure; used deterministic explanation."
            return None
        except Exception as exc:
            err = str(exc)
            # Never leak API key in error strings
            if settings.gemini_api_key:
                err = err.replace(settings.gemini_api_key, "[REDACTED]")
            self.last_error = f"Gemini fallback triggered: {err[:180]}"
            return None


gemini_provider = GeminiProvider()
