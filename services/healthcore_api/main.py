"""Application factory and router registration for the HealthCore API."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from services.api.main import router as incident_analysis_router
from .config import get_settings
from .middleware.error_handler import register_error_handlers
from .database.auth import close_database as close_auth_database
from .routers import auth, incidents, inventory, profiles, suppliers, users

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Close the lazy TinyDB connection when the application shuts down."""
    yield
    suppliers.close_database_connection()
    incidents.close_database_connection()
    inventory.close_database_connection()
    close_auth_database()


def create_app() -> FastAPI:
    """Create and configure the single modular-monolith FastAPI application."""
    application = FastAPI(
        title=settings.app_name,
        description="Central HealthCore API organized by business domain.",
        version=settings.app_version,
        lifespan=lifespan,
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Content-Type", "Authorization"],
    )
    register_error_handlers(application)

    application.include_router(suppliers.router, prefix="/api/v1/suppliers", tags=["suppliers"])
    application.include_router(auth.router, tags=["auth"])
    application.include_router(users.router, tags=["users"])
    application.include_router(profiles.router, tags=["profiles"])
    application.include_router(incident_analysis_router)
    application.include_router(incidents.router)
    application.include_router(inventory.router)

    @application.get("/api/v1/health", tags=["health"])
    def health_check() -> dict[str, str]:
        return {"status": "healthy", "service": "healthcore-api"}

    return application


app = create_app()
