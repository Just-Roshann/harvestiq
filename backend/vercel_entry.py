"""Vercel Python Services entrypoint for HARVESTIQ FastAPI backend."""
from __future__ import annotations

import os

os.environ.setdefault("VERCEL", "1")

from app.main import app  # noqa: E402,F401
