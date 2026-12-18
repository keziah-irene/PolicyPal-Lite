"""Load faq.csv with pandas, clean it and turn each row into a searchable Document."""

import logging
from pathlib import Path

import pandas as pd
from pydantic import ValidationError

from app.config import get_settings
from app.models import Document

logger = logging.getLogger(__name__)

FAQ_FILE = "faq.csv"
COLUMNS = ["question", "answer", "category"]


def load_faq(path: Path) -> pd.DataFrame:
    """Read the FAQ CSV as text columns; return an empty frame if it is missing or unreadable."""
    try:
        return pd.read_csv(path, dtype=str, keep_default_na=False)
    except FileNotFoundError:
        logger.warning("Skipped %s: file not found", path.name)
    except (pd.errors.ParserError, UnicodeDecodeError) as exc:
        logger.warning("Skipped %s: cannot parse CSV (%s)", path.name, exc)
    return pd.DataFrame(columns=COLUMNS)


def clean_faq(df: pd.DataFrame) -> pd.DataFrame:
    """Trim spaces, then drop blank rows and duplicate rows."""
    cleaned = df.reindex(columns=COLUMNS, fill_value="").fillna("")
    cleaned = cleaned.apply(lambda column: column.str.strip())
    cleaned = cleaned[(cleaned["question"] != "") & (cleaned["answer"] != "")]
    cleaned = cleaned.drop_duplicates()
    logger.info("FAQ rows: %d before cleaning, %d after", len(df), len(cleaned))
    return cleaned.reset_index(drop=True)


def faq_to_documents(df: pd.DataFrame) -> list[Document]:
    """Turn each FAQ row into a Document (title = question, content = answer)."""
    documents: list[Document] = []
    for number, row in enumerate(df.itertuples(index=False), start=1):
        try:
            documents.append(
                Document(
                    id=f"FAQ-{number:02d}",
                    title=row.question,
                    category=row.category or None,
                    content=row.answer,
                )
            )
        except ValidationError as exc:
            logger.warning("Skipped FAQ row %d: %s", number, exc.errors()[0]["msg"])
    return documents


def load_faq_documents(folder: Path | None = None) -> list[Document]:
    """Load, clean and convert faq.csv from folder (default: DATA_DIR) into Documents."""
    folder = folder or get_settings().data_dir
    return faq_to_documents(clean_faq(load_faq(folder / FAQ_FILE)))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    for doc in load_faq_documents():
        logger.info("%s [%s] %s -> %s", doc.id, doc.category, doc.title, doc.content)
