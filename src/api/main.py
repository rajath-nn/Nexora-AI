"""FastAPI application entrypoint for NEXORA AI."""

from __future__ import annotations

from contextlib import asynccontextmanager
import mimetypes
from pathlib import Path

mimetypes.init()
mimetypes.add_type("image/webp", ".webp")

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
import plotly

from src.api.dependencies import load_app_resources
from src.config import PRODUCT_IMAGES_FILES_DIR, PROJECT_ROOT
from src.api.routers import (
    assistant,
    dashboard,
    evaluation,
    experiments,
    health,
    next_action,
    recommendations,
)

LOCAL_CORS_ORIGINS = [
    "http://127.0.0.1:8000",
    "http://localhost:8000",
    "http://127.0.0.1:5500",
    "http://localhost:5500",
    "http://127.0.0.1:3000",
    "http://localhost:3000",
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load processed datasets and trained ML models once at startup."""
    app.state.resources = load_app_resources()
    yield
    app.state.resources = None


app = FastAPI(
    title="NEXORA AI API",
    description="Backend-preserving FastAPI service for NEXORA AI recommendations, next-best-action, assistant, A/B testing, and model evaluation.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=LOCAL_CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Return a sanitized 500 response without leaking internal stack traces."""
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error."},
    )


app.include_router(health.router, prefix="/api")
app.include_router(dashboard.router, prefix="/api")
app.include_router(recommendations.router, prefix="/api")
app.include_router(next_action.router, prefix="/api")
app.include_router(assistant.router, prefix="/api")
app.include_router(experiments.router, prefix="/api")
app.include_router(evaluation.router, prefix="/api")

FRONTEND_DIR = PROJECT_ROOT / "frontend"
FRONTEND_ASSETS_DIR = FRONTEND_DIR / "assets"
LOCAL_PLOTLY_JS = Path(plotly.__file__).resolve().parent / "package_data" / "plotly.min.js"


@app.get("/assets/vendor/plotly.min.js", include_in_schema=False)
def serve_local_plotly_js() -> FileResponse:
    """Serve locally bundled Plotly.js from the installed plotly package."""
    if not LOCAL_PLOTLY_JS.exists():
        raise HTTPException(status_code=404, detail="Local Plotly.js bundle not found.")
    return FileResponse(str(LOCAL_PLOTLY_JS), media_type="application/javascript")


if FRONTEND_ASSETS_DIR.exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_ASSETS_DIR)), name="frontend_assets")
if PRODUCT_IMAGES_FILES_DIR.exists():
    app.mount(
        "/product-images",
        StaticFiles(directory=str(PRODUCT_IMAGES_FILES_DIR)),
        name="product_images",
    )


@app.get("/favicon.ico", include_in_schema=False)
def serve_favicon() -> Response:
    """Return 204 No Content for browser favicon requests without 404 noise."""
    return Response(status_code=204)


@app.get("/", include_in_schema=False)
def serve_frontend_root() -> FileResponse:
    """Serve the NEXORA AI HTML5/CSS3/JS application entry page."""
    return FileResponse(str(FRONTEND_DIR / "index.html"))
