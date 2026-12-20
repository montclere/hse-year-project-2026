from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from ..config import load_settings
from ..db.database import open_database
from ..generation import Generator
from ..pipeline import Pipeline
from .auth import Auth
from .routes import private, public


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = load_settings(Path("configs/baseline.toml"))
    load_dotenv(settings.root / ".env")
    app.state.auth = Auth.load()
    app.state.engine = open_database()
    generator = Generator(settings)
    try:
        app.state.model = generator.model
        app.state.pipeline = Pipeline(settings, generator)
        yield
    finally:
        generator.client.close()
        app.state.engine.dispose()


def create_app() -> FastAPI:
    app = FastAPI(
        title="D&D 5e RAG",
        description="Получите JWT через /auth/token и вставьте access_token в Authorize. "
        "Запрос /forward использует до двух платных вызовов AITunnel.",
        lifespan=lifespan,
    )

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        # Входные данные могут содержать пароль.
        errors = [{k: err[k] for k in ("loc", "msg", "type")} for err in exc.errors()]
        return JSONResponse(status_code=422, content={"detail": errors})

    @app.exception_handler(SQLAlchemyError)
    async def database_error(request: Request, exc: SQLAlchemyError) -> JSONResponse:
        return JSONResponse(status_code=503, content={"detail": "База данных недоступна"})

    app.include_router(public)
    app.include_router(private)
    return app
