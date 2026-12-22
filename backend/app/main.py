import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.exceptions.http import register_error_handlers
from app.routes.api import router as api_router
from app.routes.health import router as health_router


def create_app() -> FastAPI:
    config = settings()
    logging.basicConfig(
        level=config.log_level, format="%(asctime)s %(levelname)s %(name)s %(message)s"
    )
    for library in ("httpx", "httpcore", "openai", "sqlalchemy.engine"):
        logging.getLogger(library).setLevel(logging.WARNING)
    app = FastAPI(title="WordPress AI Agent", version="1.0.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=[
            "Authorization",
            "Content-Type",
            "X-Workspace-ID",
            "Idempotency-Key",
        ],
    )
    register_error_handlers(app)
    app.include_router(health_router)
    app.include_router(api_router)
    return app
