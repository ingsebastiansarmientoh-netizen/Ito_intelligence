"""Punto de entrada de la API (monolito modular)."""

import logging
import uuid
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.core.config import get_settings
from app.core.db import get_sessionmaker
from app.core.security import constant_time_equals
from app.modules.audit.router import router as audit_router
from app.modules.dashboard.router import router as dashboard_router
from app.modules.documents.router import router as documents_router
from app.modules.identity.router import router as auth_router
from app.modules.platform.router import router as platform_router
from app.modules.projects.router import router as projects_router
from app.modules.tenancy.router import router as members_router

logger = logging.getLogger("ito.api")
UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
API_PREFIX = "/api/v1"


def create_app() -> FastAPI:
    settings = get_settings()
    is_prod = settings.environment == "production"
    app = FastAPI(
        title="ITO Intelligence Cloud API",
        version="0.1.0",
        docs_url=None if is_prod else "/api/docs",
        redoc_url=None,
        openapi_url=None if is_prod else "/api/openapi.json",
    )

    @app.middleware("http")
    async def request_context(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        incoming = request.headers.get("x-request-id", "")
        request.state.request_id = (
            incoming if incoming.isalnum() and len(incoming) <= 64 else uuid.uuid4().hex
        )
        # CSRF double-submit: toda petición que modifica estado debe traer la cabecera
        # igual a la cookie. Navegadores de terceros no pueden leer la cookie ni fijar la cabecera.
        if request.method in UNSAFE_METHODS and request.url.path.startswith(API_PREFIX):
            cookie = request.cookies.get(settings.csrf_cookie_name, "")
            header = request.headers.get(settings.csrf_header_name, "")
            if not cookie or not header or not constant_time_equals(cookie, header):
                return JSONResponse({"detail": "Token CSRF inválido o ausente"}, status_code=403)
        try:
            response = await call_next(request)
        except Exception:
            logger.exception("unhandled_error request_id=%s", request.state.request_id)
            response = JSONResponse(
                {"detail": "Error interno", "request_id": request.state.request_id},
                status_code=500,
            )
        response.headers["X-Request-ID"] = request.state.request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["X-Frame-Options"] = "DENY"
        if request.url.path.startswith(API_PREFIX):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.get(f"{API_PREFIX}/health/live", tags=["health"])
    def live() -> dict[str, str]:
        return {"status": "ok"}

    @app.get(f"{API_PREFIX}/health/ready", tags=["health"])
    def ready() -> JSONResponse:
        try:
            with get_sessionmaker()() as s:
                s.execute(text("SELECT 1"))
            return JSONResponse({"status": "ok"})
        except Exception:
            logger.exception("readiness_failed")
            return JSONResponse({"status": "unavailable"}, status_code=503)

    for r in (
        auth_router,
        projects_router,
        documents_router,
        members_router,
        dashboard_router,
        audit_router,
        platform_router,
    ):
        app.include_router(r, prefix=API_PREFIX)
    return app


app = create_app()
