"""Vercel serverless entry point: runs the FastAPI app from backend/app.

vercel.json sends /api/*, /docs and /openapi.json here; the static frontend is served by Vercel's CDN.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.main import app  # noqa: E402,F401
