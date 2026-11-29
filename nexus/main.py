from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import config as app_config
from . import database as database_module
from .auth import router as auth_router
from .config import DEMO_PASSWORD, validate_config
from .database import get_db
from .documents import router as documents_router
from .errors import ApiError, api_error_handler, validation_error_handler
from .models import User
from .security import hash_password


STATIC_DIR = Path(__file__).parent / "static"


def _build_lifespan(initialize_db: bool):
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if initialize_db:
            database_module.init_db()
            if app_config.SEED_DEMO_USERS:
                _seed_demo_users()
        yield

    return lifespan


def _seed_demo_users() -> None:
    db = database_module.SessionLocal()
    try:
        if db.query(User).count() > 0:
            return
        for username, role in (
            ("admin", "admin"),
            ("analyst", "analyst"),
            ("viewer", "viewer"),
        ):
            db.add(
                User(
                    username=username,
                    password_hash=hash_password(DEMO_PASSWORD),
                    role=role,
                )
            )
        db.commit()
    finally:
        db.close()


def create_app(initialize_db: bool = True) -> FastAPI:
    validate_config()
    app = FastAPI(
        title="NEXUS API",
        version="0.1.0",
        lifespan=_build_lifespan(initialize_db),
    )
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(documents_router, prefix="/api/v1")
    app.add_exception_handler(ApiError, api_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    return app


app = create_app()
