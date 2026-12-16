"""FastAPI entry point. Run from backend/:  uvicorn app.main:app --reload"""
import logging
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.exceptions import AppError
from app.routers import auth, bookings, chats, meta, notifications, sessions, users

log = logging.getLogger("learners")

app = FastAPI(title="Learners – Peer Tutoring API", version="1.0.0")

if settings.cors_list:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_list,
        allow_methods=["*"],
        allow_headers=["*"],
    )


@app.exception_handler(AppError)
async def app_error_handler(_: Request, exc: AppError):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


@app.exception_handler(RequestValidationError)
async def validation_handler(_: Request, exc: RequestValidationError):
    """Readable 422 messages: {"detail": "title: ...", "errors": [...]}."""
    errors = []
    for e in exc.errors():
        field = ".".join(str(p) for p in e["loc"] if p not in ("body", "query", "path"))
        msg = e["msg"].removeprefix("Value error, ")
        errors.append({"field": field, "message": msg})
    detail = "; ".join(f"{x['field']}: {x['message']}" if x["field"] else x["message"] for x in errors)
    return JSONResponse(status_code=422, content={"detail": detail, "errors": errors})


@app.exception_handler(Exception)
async def unexpected_handler(_: Request, exc: Exception):
    log.exception("Unhandled error", exc_info=exc)  # full trace in the server log only
    return JSONResponse(status_code=500, content={"detail": "Something went wrong. Please try again."})


app.include_router(meta.router)
app.include_router(auth.router)
app.include_router(sessions.router)
app.include_router(bookings.router)
app.include_router(users.router)
app.include_router(notifications.router)
app.include_router(chats.router)

# Serve the frontend from the same origin (http://localhost:8000/), so no CORS is needed.
FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"
if FRONTEND_DIR.is_dir():
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
