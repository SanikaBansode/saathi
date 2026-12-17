"""MindCare FastAPI application entry point."""

from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import UTC, datetime

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import REPO_ROOT, get_settings
from app.db import SessionLocal, init_db
from app.routers import (
    auth,
    calm,
    challenges,
    family,
    journal,
    lift,
    progress,
    quiz,
    reframe,
    roleplay,
    safety,
    users,
)
from app.security import validate_security_settings
from app.services.llm import get_llm
from app.services.seed_service import seed_challenges

settings = get_settings()

# Built React app. When present, the backend serves the app itself, so the whole
# product runs from one server (no Node or Vite needed, no /api proxy needed).
FRONTEND_DIST = REPO_ROOT / "frontend" / "dist"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    validate_security_settings()
    init_db()
    with SessionLocal() as db:
        seed_challenges(db)
    yield


app = FastAPI(
    title="Saathi API",
    description="Confidence coach for students. Self-help only, not therapy or diagnosis.",
    version=settings.app_version,
    lifespan=lifespan,
)


@app.middleware("http")
async def accept_api_prefix(request: Request, call_next):
    """Accept both `/auth/login` and `/api/auth/login` on the same server.

    The React client always calls `/api/...`. Single-server mode serves the app
    on the API port, so the prefix is removed here. The original path is kept
    so unknown `/api/...` paths still return a JSON 404.
    """
    path = request.scope["path"]
    request.scope["mindcare_original_path"] = path
    if path == "/api" or path.startswith("/api/"):
        request.scope["path"] = path[4:] or "/"
        raw_path = request.scope.get("raw_path")
        if raw_path:
            request.scope["raw_path"] = raw_path[4:]
    return await call_next(request)


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(quiz.router)
app.include_router(challenges.router)
app.include_router(journal.router)
app.include_router(roleplay.router)
app.include_router(reframe.router)
app.include_router(calm.router)
app.include_router(family.router)
app.include_router(lift.router)
app.include_router(progress.router)
app.include_router(safety.router)


@app.get("/health", tags=["health"])
def health() -> dict:
    return {
        "status": "ok",
        "app": settings.app_name,
        "version": settings.app_version,
        "llm_provider": get_llm().name,
        "time": datetime.now(UTC).isoformat(),
    }


@app.exception_handler(RuntimeError)
async def runtime_error_handler(_request: Request, exc: RuntimeError) -> JSONResponse:
    # Configuration problems (for example a missing FERNET_KEY) get a clear message.
    return JSONResponse(status_code=500, content={"detail": str(exc)})


if (FRONTEND_DIST / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")


@app.get("/{full_path:path}", include_in_schema=False)
def serve_frontend(full_path: str, request: Request) -> FileResponse:
    """Serve the built React app (single-server mode) with a fallback to index.html."""
    original = request.scope.get("mindcare_original_path", request.url.path)
    if original == "/api" or original.startswith("/api/"):
        raise HTTPException(status_code=404, detail="Not Found")

    index = FRONTEND_DIST / "index.html"
    if not index.is_file():
        raise HTTPException(
            status_code=404,
            detail="Frontend build not found. Run `npm run build` in frontend/, or use the Vite dev server.",
        )
    if full_path:
        dist_root = FRONTEND_DIST.resolve()
        candidate = (FRONTEND_DIST / full_path).resolve()
        if candidate.is_file() and (candidate == dist_root or dist_root in candidate.parents):
            return FileResponse(candidate)
    return FileResponse(index)
