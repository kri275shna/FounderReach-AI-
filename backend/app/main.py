"""FastAPI application factory and router registration."""

import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.routers import auth, dashboard, emails, founders, health, matches, outreach, profile, resumes, startups

logger = logging.getLogger("founderreach")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()

    app = FastAPI(
        title=settings.APP_NAME,
        version="0.1.0",
        description="AI-powered Indian startup discovery, explainable matching, and cold-email outreach CRM.",
        openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled error during %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=500,
            content={"detail": "An unexpected internal error occurred."},
        )

    app.include_router(health.router, prefix=settings.API_V1_PREFIX)
    app.include_router(auth.router, prefix=settings.API_V1_PREFIX)
    app.include_router(profile.router, prefix=settings.API_V1_PREFIX)
    app.include_router(resumes.router, prefix=settings.API_V1_PREFIX)
    app.include_router(matches.router, prefix=settings.API_V1_PREFIX)
    app.include_router(startups.router, prefix=settings.API_V1_PREFIX)
    app.include_router(founders.router, prefix=settings.API_V1_PREFIX)
    app.include_router(emails.router, prefix=settings.API_V1_PREFIX)
    app.include_router(outreach.router, prefix=settings.API_V1_PREFIX)
    app.include_router(dashboard.router, prefix=settings.API_V1_PREFIX)

    return app


app = create_app()
