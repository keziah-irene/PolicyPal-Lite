"""Assertion-based checks for the loader, FAQ cleaner, config, models, search and API.

Run from the project root:  python scripts/check_loader.py
Exits 0 if every check passes, 1 otherwise.
"""

import json
import logging
import sys
import tempfile
from pathlib import Path
from typing import Any

from pydantic import ValidationError

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.config import load_settings  # noqa: E402
from app.faq_cleaner import clean_faq, faq_to_documents, load_faq  # noqa: E402
from app.loader import load_all_documents, load_documents  # noqa: E402
from app.models import Answer, Document, Question  # noqa: E402
from app.search import NO_MATCH_ANSWER, answer_question, search  # noqa: E402
from app.remote import RemoteFetchError, fetch_json  # noqa: E402
import httpx  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402

VALID_IDS = {"POL-ITS-002", "leave_policy", "POL-TRV-001", "POL-WFH-003"}


class LogCapture(logging.Handler):
    """Collect log messages so checks can assert on warnings."""

    def __init__(self) -> None:
        super().__init__()
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(record.getMessage())


def load_with_logs(folder: Path) -> tuple[list[Document], list[str]]:
    """Load documents from folder and return them with the log messages produced."""
    capture = LogCapture()
    logger = logging.getLogger("app.loader")
    logger.addHandler(capture)
    logger.setLevel(logging.INFO)
    try:
        return load_documents(folder), capture.messages
    finally:
        logger.removeHandler(capture)


DOCS, LOGS = load_with_logs(ROOT / "data")
IDS = {doc.id for doc in DOCS}


# Loader: real data/ folder

def check_valid_files_loaded() -> None:
    assert VALID_IDS <= IDS, f"missing: {VALID_IDS - IDS}"
    assert all(isinstance(doc, Document) for doc in DOCS)


def check_loaded_file_count() -> None:
    assert len(DOCS) == 4, f"expected 4 documents, got {len(DOCS)}: {sorted(IDS)}"


def check_broken_file_skipped() -> None:
    assert "POL-EXP-004" not in IDS
    assert any("broken_policy.json" in m and "malformed JSON" in m for m in LOGS), LOGS


def check_faq_csv_left_to_faq_cleaner() -> None:
    assert any("faq.csv" in m and "FAQ cleaner" in m for m in LOGS), LOGS
    assert not any("faq.csv" in m and "unsupported" in m for m in LOGS), LOGS


def check_incomplete_file_skipped() -> None:
    assert "POL-COC-005" not in IDS
    assert any("incomplete_policy.json" in m and "title" in m for m in LOGS), LOGS


def check_documents_have_content() -> None:
    for doc in DOCS:
        assert doc.id and doc.title and doc.content, f"empty field in {doc.id}"


def check_txt_document_shape() -> None:
    leave = next((d for d in DOCS if d.id == "leave_policy"), None)
    assert leave is not None, "leave_policy.txt not loaded"
    assert leave.title == "Leave Policy"
    assert "20 days" in leave.content


# Loader: edge cases in a temporary folder

def check_edge_cases_skipped() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / "empty.txt").write_text("   ", encoding="utf-8")
        (folder / "list.json").write_text(json.dumps([1, 2]), encoding="utf-8")
        (folder / "binary.txt").write_bytes(b"\xff\xfe\x00bad")
        (folder / "notes.md").write_text("# Notes", encoding="utf-8")
        (folder / "good.json").write_text(
            json.dumps({"id": "G1", "title": "Good", "content": "Text."}), encoding="utf-8"
        )
        docs, logs = load_with_logs(folder)
    assert [d.id for d in docs] == ["G1"], docs
    for name in ("empty.txt", "list.json", "binary.txt"):
        assert any(name in m for m in logs), f"no warning for {name}: {logs}"
    assert any("notes.md" in m and "unsupported" in m for m in logs), logs


def check_missing_folder_returns_empty() -> None:
    docs, logs = load_with_logs(ROOT / "no_such_folder")
    assert docs == []
    assert any("not found" in m for m in logs), logs


# Models: each must reject invalid input

def rejected(model: type, data: dict[str, Any]) -> bool:
    """Return True if model raises ValidationError for data."""
    try:
        model(**data)
    except ValidationError:
        return True
    return False


VALID_DOC: dict[str, Any] = {"id": "D1", "title": "Test", "content": "Some text."}

INVALID_INPUTS: dict[type, list[dict[str, Any]]] = {
    Document: [
        {k: v for k, v in VALID_DOC.items() if k != "title"},  # missing title
        {**VALID_DOC, "content": ""},  # empty content
        {**VALID_DOC, "id": None},  # id not a string
        {**VALID_DOC, "last_updated": "not-a-date"},  # bad date
        {**VALID_DOC, "title": "   "},  # spaces-only title
    ],
    Question: [
        {"text": ""},  # empty
        {"text": "   "},  # spaces only
        {"text": "x" * 301},  # too long
        {"text": 123},  # not a string
    ],
    Answer: [
        {"sources": []},  # missing answer
        {"answer": "x", "score": -1},  # negative score
        {"answer": "x", "score": "high"},  # score not a number
        {"answer": "x", "sources": "leave_policy"},  # sources not a list
    ],
}


def check_models_reject_invalid_input() -> None:
    for model, cases in INVALID_INPUTS.items():
        accepted = [case for case in cases if not rejected(model, case)]
        assert not accepted, f"{model.__name__} accepted: {accepted}"


def check_models_accept_valid_input() -> None:
    assert Document(**VALID_DOC).id == "D1"
    assert Question(text="x" * 300).text == "x" * 300
    assert Answer(answer="No matching policy found").sources == []


# Config

def check_config_reads_env_file() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        env = Path(tmp) / ".env"
        env.write_text(
            "# comment\nDATA_DIR=other\nREMOTE_URL=https://example.com/p.json\nREQUEST_TIMEOUT=2.5\n",
            encoding="utf-8",
        )
        settings = load_settings(env)
    assert settings.data_dir == ROOT / "other", settings.data_dir
    assert settings.remote_url == "https://example.com/p.json"
    assert settings.request_timeout == 2.5


def check_config_defaults_without_env_file() -> None:
    settings = load_settings(ROOT / "no_such.env")
    assert settings.data_dir == ROOT / "data"
    assert settings.request_timeout == 5.0


def check_config_rejects_bad_timeout() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        env = Path(tmp) / ".env"
        env.write_text("REQUEST_TIMEOUT=abc\n", encoding="utf-8")
        try:
            load_settings(env)
        except ValidationError:
            return
    raise AssertionError("REQUEST_TIMEOUT=abc was accepted")


# FAQ cleaner

FAQ_RAW = load_faq(ROOT / "data" / "faq.csv")
FAQ = clean_faq(FAQ_RAW)


def check_faq_row_counts() -> None:
    assert len(FAQ_RAW) == 19, len(FAQ_RAW)
    assert len(FAQ) == 15, len(FAQ)


def check_faq_no_blank_or_duplicate_rows() -> None:
    assert not (FAQ["question"] == "").any() and not (FAQ["answer"] == "").any()
    assert not FAQ.duplicated().any()


def check_faq_no_extra_spaces() -> None:
    for column in FAQ.columns:
        assert (FAQ[column] == FAQ[column].str.strip()).all(), column


def check_faq_entries_searchable() -> None:
    everything = DOCS + faq_to_documents(FAQ)
    results = search("Can I use a personal USB drive?", everything)
    assert results and results[0].doc_id.startswith("FAQ-"), [r.doc_id for r in results]


def check_load_all_documents_count() -> None:
    docs = load_all_documents(ROOT / "data")
    assert len(docs) == 4 + 15, len(docs)


# Search

def check_leave_question_finds_leave_policy() -> None:
    results = search("How many days of annual leave do I get?", DOCS)
    assert results and results[0].doc_id == "leave_policy", [r.doc_id for r in results]


def check_hotel_question_finds_travel_policy() -> None:
    results = search("What is the hotel cap per night?", DOCS)
    assert results and results[0].doc_id == "POL-TRV-001", [r.doc_id for r in results]


def check_vpn_question_finds_it_or_wfh() -> None:
    ids = {r.doc_id for r in search("VPN", DOCS)}
    assert {"POL-ITS-002", "POL-WFH-003"} <= ids, ids


def check_never_more_than_three_results() -> None:
    results = search("policy leave travel password home annual employees", DOCS)
    assert len(results) <= 3, len(results)


def check_results_sorted_by_score() -> None:
    scores = [r.score for r in search("leave days travel", DOCS)]
    assert scores == sorted(scores, reverse=True), scores


def check_no_match_returns_empty() -> None:
    assert search("spaceship", DOCS) == []


def check_stop_words_only_returns_empty() -> None:
    assert search("what is the", DOCS) == []


def check_answer_question_no_match() -> None:
    answer = answer_question("spaceship", DOCS)
    assert answer.answer == NO_MATCH_ANSWER and answer.sources == [] and answer.score == 0, answer


# API (TestClient runs the startup lifespan, so data is loaded once per client)

def check_api_routes() -> None:
    with TestClient(app) as client:
        health = client.get("/health")
        assert health.status_code == 200, health.text
        assert health.json() == {"status": "ok", "documents_loaded": 4, "faqs_loaded": 15}, health.json()

        documents = client.get("/documents")
        assert documents.status_code == 200, documents.text
        items = documents.json()
        assert {item["id"] for item in items} == VALID_IDS, items
        assert all(set(item) == {"id", "title", "category"} for item in items), items

        leave = client.post("/ask", json={"text": "How many days of annual leave do I get?"})
        assert leave.status_code == 200, leave.text
        body = leave.json()
        assert body["sources"][0] == "leave_policy" and body["score"] > 0, body

        none = client.post("/ask", json={"text": "spaceship"}).json()
        assert none == {"answer": NO_MATCH_ANSWER, "sources": [], "score": 0.0}, none

        for bad in ({"text": ""}, {"text": "x" * 301}, {}):
            response = client.post("/ask", json=bad)
            assert response.status_code == 422, (bad, response.status_code)


# Remote fetch (httpx.MockTransport, so no network is used)

def mock_transport(handler: Any) -> tuple[httpx.MockTransport, list[int]]:
    """Wrap handler in a MockTransport that counts the calls it receives."""
    calls: list[int] = []

    def counted(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return handler(request)

    return httpx.MockTransport(counted), calls


def fetch_error(**kwargs: Any) -> str:
    """Call fetch_json expecting RemoteFetchError; return its message."""
    try:
        fetch_json("https://example.com/p.json", timeout=1, backoff=0, **kwargs)
    except RemoteFetchError as exc:
        return str(exc)
    raise AssertionError("fetch_json did not fail")


def check_remote_returns_json() -> None:
    transport, _ = mock_transport(lambda r: httpx.Response(200, json=[{"id": 1}]))
    assert fetch_json("https://example.com/p.json", transport=transport) == [{"id": 1}]


def check_remote_retries_then_fails_clearly() -> None:
    transport, calls = mock_transport(lambda r: httpx.Response(503))
    message = fetch_error(max_retries=3, transport=transport)
    assert len(calls) == 4, len(calls)
    assert "after 4 attempt(s)" in message and "503" in message, message


def check_remote_retries_connect_errors() -> None:
    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    transport, calls = mock_transport(refuse)
    message = fetch_error(max_retries=2, transport=transport)
    assert len(calls) == 3 and "ConnectError" in message, (len(calls), message)


def check_remote_does_not_retry_404() -> None:
    transport, calls = mock_transport(lambda r: httpx.Response(404))
    message = fetch_error(max_retries=3, transport=transport)
    assert len(calls) == 1 and "HTTP 404" in message, (len(calls), message)


def check_remote_rejects_invalid_json() -> None:
    transport, _ = mock_transport(lambda r: httpx.Response(200, text="<html>"))
    assert "not valid JSON" in fetch_error(transport=transport)


def main() -> int:
    checks = [obj for name, obj in globals().items() if name.startswith("check_")]
    failed = 0
    for check in checks:
        try:
            check()
            print(f"PASS  {check.__name__}")
        except AssertionError as exc:
            failed += 1
            print(f"FAIL  {check.__name__}: {exc}")
        except Exception as exc:  # a broken check must not stop the others
            failed += 1
            print(f"ERROR {check.__name__}: {type(exc).__name__}: {exc}")
    print(f"\n{len(checks) - failed}/{len(checks)} checks passed.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
