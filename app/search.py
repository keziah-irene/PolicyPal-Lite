"""Keyword search over policy documents."""

import re
import sys
from collections import Counter
from dataclasses import dataclass

from app.models import Answer, Document

NO_MATCH_ANSWER: str = "No matching policy found"
STOP_WORDS: set[str] = {
    "a", "an", "and", "are", "can", "do", "does", "for", "how", "i", "in",
    "is", "it", "many", "much", "my", "of", "on", "or", "per", "the", "to", "what",
    "when", "where", "who", "with",
}
TOP_N: int = 3
SNIPPET_LENGTH: int = 150


@dataclass
class SearchResult:
    """One matching document: its id, keyword-hit score and a short text snippet."""

    doc_id: str
    score: int
    snippet: str


def tokenize(text: str) -> list[str]:
    """Lowercase text and split it into words (letters and digits only)."""
    return re.findall(r"[a-z0-9]+", text.lower())


def keywords(question: str) -> set[str]:
    """Return the question's keywords, without stop words."""
    return {word for word in tokenize(question) if word not in STOP_WORDS}


def score(document: Document, terms: set[str]) -> int:
    """Count how many times the keywords appear in the document's title and content."""
    counts = Counter(tokenize(f"{document.title} {document.content}"))
    return sum(counts[term] for term in terms)


def make_snippet(content: str, terms: set[str], length: int = SNIPPET_LENGTH) -> str:
    """Return the first sentence containing a keyword, shortened to length characters."""
    sentences = re.split(r"(?<=[.!?])\s+", content.strip())
    sentence = next((s for s in sentences if terms & set(tokenize(s))), sentences[0])
    return sentence if len(sentence) <= length else sentence[: length - 3].rstrip() + "..."


def search(question: str, documents: list[Document], top_n: int = TOP_N) -> list[SearchResult]:
    """Return up to top_n documents with at least one keyword hit, best first."""
    terms = keywords(question)
    if not terms:
        return []
    results = [
        SearchResult(
            doc_id=doc.id,
            score=score(doc, terms),
            snippet=make_snippet(doc.content, terms),
        )
        for doc in documents
    ]
    matches = [result for result in results if result.score > 0]
    matches.sort(key=lambda result: (-result.score, result.doc_id))
    return matches[:top_n]


def answer_question(question: str, documents: list[Document]) -> Answer:
    """Answer with the best match's snippet, all matched ids as sources and the top score."""
    results = search(question, documents)
    if not results:
        return Answer(answer=NO_MATCH_ANSWER)
    return Answer(
        answer=results[0].snippet,
        sources=[result.doc_id for result in results],
        score=results[0].score,
    )


if __name__ == "__main__":
    import logging

    from app.loader import load_all_documents

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    log = logging.getLogger("search")
    query = " ".join(sys.argv[1:]) or "How many days of annual leave do I get?"
    log.info("Question: %s", query)
    log.info("Keywords: %s", sorted(keywords(query)))
    found = search(query, load_all_documents())
    if not found:
        log.info("No matching policy found")
    for rank, result in enumerate(found, start=1):
        log.info("  %d. %-14s score=%-3d %s", rank, result.doc_id, result.score, result.snippet)
