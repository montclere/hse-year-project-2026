from collections.abc import Iterator
from time import perf_counter
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from openai import APIError, APITimeoutError
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import history
from ..db.models import Prediction
from ..generation import InvalidModelResponse
from ..pipeline import Pipeline
from ..statistics import Statistics, summarize
from .auth import Auth, require_admin
from .schemas import (
    Answer,
    Error,
    Health,
    HistoryItem,
    Info,
    Login,
    Question,
    Source,
    Status,
    Token,
    Version,
)

public = APIRouter()
private = APIRouter(
    dependencies=[Depends(require_admin)],
    responses={
        401: {"model": Error, "description": "Нет действительного JWT"},
        403: {"model": Error, "description": "Нет доступа"},
        503: {"model": Error, "description": "Сервис не готов"},
    },
)


def get_session(request: Request) -> Iterator[Session]:
    with Session(request.app.state.engine, expire_on_commit=False) as session:
        yield session


Database = Annotated[Session, Depends(get_session)]


def check_ready(request: Request, session: Session) -> None:
    pipeline: Pipeline = request.app.state.pipeline
    if not all(len(indices) for indices in pipeline.retriever.positions.values()):
        raise HTTPException(503, "Загружены не все редакции правил")
    session.execute(select(Prediction.id).limit(1))
    session.rollback()  # Освобождаем соединение до обращения к LLM.


@public.get("/info", summary="Назначение сервиса и модель")
def info(request: Request) -> Info:
    return Info(
        description="Ответы по SRD на русском языке. Поиск BM25 после перевода вопроса.",
        model=request.app.state.model,
        versions=["2014", "2024"],
    )


@public.get("/health", summary="Проверить корпус и БД", responses={503: {"model": Error}})
def health(request: Request, session: Database) -> Health:
    check_ready(request, session)
    return Health()


@public.post("/auth/token", summary="Получить JWT", responses={401: {"model": Error}})
def token(login: Login, request: Request) -> Token:
    auth: Auth = request.app.state.auth
    return auth.issue(login)


@private.post(
    "/forward",
    summary="Задать вопрос по правилам выбранной редакции",
    responses={502: {"model": Error}, 504: {"model": Error}},
)
def forward(body: Question, request: Request, session: Database) -> Answer:
    check_ready(request, session)
    pipeline: Pipeline = request.app.state.pipeline
    prediction = Prediction(
        question=body.question,
        version=body.version,
        model=request.app.state.model,
        status="error",
        sources=[],
    )
    error_code: int | None = None
    start = perf_counter()
    try:
        answer = pipeline.ask(body.question, body.version)["answer"]
        if answer["format_errors"] or "\x00" in answer["answer"]:
            raise InvalidModelResponse("Некорректный формат ответа")
    except (APIError, InvalidModelResponse) as exc:
        error_code = 504 if isinstance(exc, APITimeoutError) else 502
    else:
        prediction.status = answer["status"]
        prediction.answer = answer["answer"]
        prediction.sources = [Source.model_validate(s).model_dump() for s in answer["sources"]]

    prediction.duration_ms = round((perf_counter() - start) * 1000, 2)
    history.save(session, prediction)
    if error_code:
        raise HTTPException(error_code, "Не удалось получить корректный ответ модели")
    return Answer.model_validate(prediction)


@private.get("/history", summary="История вопросов от новых к старым")
def get_history(
    session: Database,
    version: Version | None = None,
    status: Status | None = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> list[HistoryItem]:
    rows = history.fetch(session, version, status, limit, offset)
    return [HistoryItem.model_validate(row) for row in rows]


@private.delete("/history", status_code=204, summary="Удалить всю историю и обнулить статистику")
def clear_history(session: Database) -> None:
    history.clear(session)


@private.get("/stats", summary="Число вызовов и время работы RAG в миллисекундах")
def stats(session: Database) -> Statistics:
    return summarize(history.measurements(session))
