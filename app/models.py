"""Pydantic models for policy documents, questions and answers."""

from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class Document(BaseModel):
    """A policy document loaded from data/."""

    model_config = ConfigDict(str_strip_whitespace=True)

    id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    category: str | None = None
    content: str = Field(min_length=1)
    last_updated: date | None = None


class DocumentSummary(BaseModel):
    """The public view of a policy document, as listed by GET /documents."""

    id: str
    title: str
    category: str | None = None


class Health(BaseModel):
    """Service status returned by GET /health."""

    status: str
    documents_loaded: int = Field(ge=0)
    faqs_loaded: int = Field(ge=0)


class Question(BaseModel):
    """A question asked by an employee."""

    model_config = ConfigDict(str_strip_whitespace=True)

    text: str = Field(min_length=1, max_length=300)


class Answer(BaseModel):
    """The response to a question."""

    answer: str
    sources: list[str] = Field(default_factory=list)
    score: float = Field(default=0.0, ge=0)
