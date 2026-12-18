"""FastAPI app: routes only. Documents and FAQs are loaded and validated once at startup."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request

from app.config import get_settings
from app.faq_cleaner import load_faq_documents
from app.loader import load_documents
from app.models import Answer, Document, DocumentSummary, Health, Question
from app.search import answer_question

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Load policies and FAQs once and keep them on app.state for every request."""
    data_dir = get_settings().data_dir
    app.state.policies = load_documents(data_dir)
    app.state.faqs = load_faq_documents(data_dir)
    logger.info(
        "Loaded %d policy document(s) and %d FAQ(s) from %s",
        len(app.state.policies), len(app.state.faqs), data_dir,
    )
    yield


app = FastAPI(title="PolicyPal Lite", lifespan=lifespan)


def policies(request: Request) -> list[Document]:
    """Return the policy documents loaded at startup."""
    return request.app.state.policies


def faqs(request: Request) -> list[Document]:
    """Return the FAQ documents loaded at startup."""
    return request.app.state.faqs


@app.get("/health", response_model=Health)
def health(request: Request) -> Health:
    """Report that the service is up and how much data it loaded."""
    return Health(
        status="ok",
        documents_loaded=len(policies(request)),
        faqs_loaded=len(faqs(request)),
    )


@app.get("/documents", response_model=list[DocumentSummary])
def list_documents(request: Request) -> list[DocumentSummary]:
    """List the loaded policy documents (id, title, category)."""
    return [DocumentSummary.model_validate(doc.model_dump()) for doc in policies(request)]


@app.post("/ask", response_model=Answer)
def ask(question: Question, request: Request) -> Answer:
    """Answer a question by keyword matching over policies and FAQs."""
    return answer_question(question.text, policies(request) + faqs(request))
