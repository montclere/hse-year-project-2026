from collections.abc import Sequence

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from .models import Prediction


def save(session: Session, prediction: Prediction) -> None:
    session.add(prediction)
    session.commit()


def fetch(
    session: Session, version: str | None, status: str | None, limit: int, offset: int
) -> Sequence[Prediction]:
    query = select(Prediction)
    if version:
        query = query.where(Prediction.version == version)
    if status:
        query = query.where(Prediction.status == status)
    return session.scalars(query.order_by(Prediction.id.desc()).limit(limit).offset(offset)).all()


def clear(session: Session) -> None:
    session.execute(delete(Prediction))
    session.commit()


def measurements(session: Session) -> list[tuple[str, str, float]]:
    query = select(Prediction.version, Prediction.status, Prediction.duration_ms)
    return [(v, s, t) for v, s, t in session.execute(query)]
