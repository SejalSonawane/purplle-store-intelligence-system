"""
FastAPI application factory and startup configuration.
"""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.core.config import settings
from app.db.init_db import create_tables
from app.db.session import engine
from app.api.v1.router import api_router

DASHBOARD_DIR = Path(__file__).resolve().parent.parent / "dashboard"
templates = Jinja2Templates(directory=str(DASHBOARD_DIR / "templates"))


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await create_tables()
    yield
    # Shutdown
    await engine.dispose()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    app.include_router(api_router, prefix="/api/v1")

    app.mount(
        "/static",
        StaticFiles(directory=str(DASHBOARD_DIR / "static")),
        name="static",
    )

    @app.get("/", include_in_schema=False)
    async def dashboard(request: Request):
        """Serve the Store Intelligence dashboard."""
        return templates.TemplateResponse("index.html", {"request": request})

    @app.get("/health", tags=["health"])
    async def health_check():
        return JSONResponse(content={"status": "ok", "version": settings.app_version})

    return app


app = create_app()
