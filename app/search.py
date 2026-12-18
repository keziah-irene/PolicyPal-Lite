"""Keyword search over policy documents."""

import re
import sys
from collections import Counter

STOP_WORDS = {
    "a", "an", "and", "are", "can", "do", "does", "for", "how", "i", "in",
    "is", "it", "many", "much", "my", "of", "on", "or", "the", "to", "what",
    "when", "where", "who", "with",
}
TOP_N = 3


def tokenize(text: str) -> list[str]:
    """Lowercase text and split it into words (letters and digits only)."""
    return re.findall(r"[a-z0-9]+", text.lower())


def keywords(question: str) -> set[str]:
    """Return the question's keywords, without stop words."""
    return {word for word in tokenize(question) if word not in STOP_WORDS}


def score(document: dict, terms: set[str]) -> int:
    """Count how many times the keywords appear in the document's title and content."""
    counts = Counter(tokenize(f"{document.get('title', '')} {document.get('content', '')}"))
    return sum(counts[term] for term in terms)


def search(question: str, documents: list[dict], top_n: int = TOP_N) -> list[dict]:
    """Return up to top_n documents with at least one keyword hit, best first."""
    terms = keywords(question)
    if not terms:
        return []
    scored = [{**doc, "score": score(doc, terms)} for doc in documents]
    matches = [doc for doc in scored if doc["score"] > 0]
    matches.sort(key=lambda doc: (-doc["score"], doc.get("id", "")))
    return matches[:top_n]


if __name__ == "__main__":
    import logging

    from app.loader import load_documents

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    log = logging.getLogger("search")
    query = " ".join(sys.argv[1:]) or "How many days of annual leave do I get?"
    log.info("Question: %s", query)
    log.info("Keywords: %s", sorted(keywords(query)))
    results = search(query, load_documents())
    if not results:
        log.info("No matching policy found")
    for rank, doc in enumerate(results, start=1):
        log.info("  %d. %-20s score=%d", rank, doc["id"], doc["score"])
