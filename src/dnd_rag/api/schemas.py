from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr

Version = Literal["2014", "2024"]
Status = Literal["answered", "insufficient_evidence", "error"]


class Info(BaseModel):
    description: str
    model: str
    versions: list[Version]


class Health(BaseModel):
    status: Literal["ready"] = "ready"


class Error(BaseModel):
    detail: str


class Login(BaseModel):
    username: str = Field(min_length=1, max_length=128)
    password: SecretStr = Field(min_length=1, max_length=256)


class Token(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


class Question(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    question: str = Field(
        min_length=1,
        max_length=2000,
        pattern=r"^[^\x00]+$",
        examples=["Как работает Контрзаклинание?"],
    )
    version: Version


class Source(BaseModel):
    chunk_id: str
    source_id: str
    source_url: str
    section_path: list[str]
    pages: list[int]
    line_start: int | None


class HistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    question: str
    version: Version
    model: str
    status: Status
    answer: str | None
    sources: list[Source]
    duration_ms: float


class Answer(HistoryItem):
    status: Literal["answered", "insufficient_evidence"]
    answer: str
