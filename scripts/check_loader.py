"""Assertion-based checks for app/loader.py and app/search.py.

Run from the project root:  python scripts/check_loader.py
Exits 0 if every check passes, 1 otherwise.
"""

import json
import logging
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.loader import load_documents  # noqa: E402
from app.search import search  # noqa: E402

VALID_SOURCES = {
    "it_security_policy.json",
    "leave_policy.txt",
    "travel_policy.json",
    "wfh_policy.json",
}


class LogCapture(logging.Handler):
    """Collect log messages so checks can assert on warnings."""

    def __init__(self) -> None:
        super().__init__()
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(record.getMessage())


def load_with_logs(folder: Path) -> tuple[list[dict], list[str]]:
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
SOURCES = {doc["source"] for doc in DOCS}


# Loader: real data/ folder

def check_valid_files_loaded() -> None:
    assert VALID_SOURCES <= SOURCES, f"missing: {VALID_SOURCES - SOURCES}"


def check_loaded_file_count() -> None:
    # 4 valid files + incomplete_policy.json (title not validated yet, see T-05)
    assert len(DOCS) == 5, f"expected 5 documents, got {len(DOCS)}: {sorted(SOURCES)}"


def check_broken_file_skipped() -> None:
    assert "broken_policy.json" not in SOURCES
    assert any("broken_policy.json" in m and "malformed JSON" in m for m in LOGS), LOGS


def check_unsupported_file_skipped() -> None:
    assert "faq.csv" not in SOURCES
    assert any("faq.csv" in m and "unsupported" in m for m in LOGS), LOGS


def check_incomplete_file_has_no_title() -> None:
    incomplete = [d for d in DOCS if d["source"] == "incomplete_policy.json"]
    assert len(incomplete) == 1, "incomplete_policy.json not loaded"
    assert "title" not in incomplete[0], "incomplete_policy.json unexpectedly has a title"


def check_documents_have_content() -> None:
    for doc in DOCS:
        assert doc.get("id") and doc.get("content"), f"empty id/content in {doc['source']}"


def check_txt_document_shape() -> None:
    leave = next((d for d in DOCS if d["source"] == "leave_policy.txt"), None)
    assert leave is not None, "leave_policy.txt not loaded"
    assert leave["id"] == "leave_policy"
    assert leave["title"] == "Leave Policy"
    assert "20 days" in leave["content"]


# Loader: edge cases in a temporary folder

def check_edge_cases_skipped() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / "empty.txt").write_text("   ", encoding="utf-8")
        (folder / "list.json").write_text(json.dumps([1, 2]), encoding="utf-8")
        (folder / "binary.txt").write_bytes(b"\xff\xfe\x00bad")
        (folder / "good.json").write_text(json.dumps({"id": "G1", "title": "Good"}), encoding="utf-8")
        docs, logs = load_with_logs(folder)
    assert [d["source"] for d in docs] == ["good.json"], docs
    for name in ("empty.txt", "list.json", "binary.txt"):
        assert any(name in m for m in logs), f"no warning for {name}: {logs}"


def check_missing_folder_returns_empty() -> None:
    docs, logs = load_with_logs(ROOT / "no_such_folder")
    assert docs == []
    assert any("not found" in m for m in logs), logs


# Search

def check_leave_question_finds_leave_policy() -> None:
    results = search("How many days of annual leave do I get?", DOCS)
    assert results and results[0]["id"] == "leave_policy", [r["id"] for r in results]


def check_hotel_question_finds_travel_policy() -> None:
    results = search("hotel cap", DOCS)
    assert results and results[0]["source"] == "travel_policy.json", [r["id"] for r in results]


def check_vpn_question_finds_it_or_wfh() -> None:
    ids = {r["source"] for r in search("VPN", DOCS)}
    assert {"it_security_policy.json", "wfh_policy.json"} <= ids, ids


def check_never_more_than_three_results() -> None:
    results = search("policy leave travel password home annual employees", DOCS)
    assert len(results) <= 3, len(results)


def check_results_sorted_by_score() -> None:
    scores = [r["score"] for r in search("leave days travel", DOCS)]
    assert scores == sorted(scores, reverse=True), scores


def check_no_match_returns_empty() -> None:
    assert search("spaceship", DOCS) == []


def check_stop_words_only_returns_empty() -> None:
    assert search("what is the", DOCS) == []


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
