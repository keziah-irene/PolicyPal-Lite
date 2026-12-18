"""Load policy files (.txt and .json) from the data folder and validate them as Documents."""

import json
import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from app.config import get_settings
from app.faq_cleaner import FAQ_FILE, load_faq_documents
from app.models import Document

logger = logging.getLogger(__name__)

class LoaderError(Exception):
    """Raised when a file is readable but its content is not a valid policy."""


def load_text(path: Path) -> dict[str, Any]:
    """Read a .txt policy file into a dictionary."""
    content = path.read_text(encoding="utf-8").strip()
    if not content:
        raise LoaderError("file is empty")
    return {
        "id": path.stem,
        "title": path.stem.replace("_", " ").title(),
        "content": content,
        "source": path.name,
    }


def load_json(path: Path) -> dict[str, Any]:
    """Read a .json policy file (one JSON object) into a dictionary."""
    data: Any = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise LoaderError(f"expected a JSON object, got {type(data).__name__}")
    data["source"] = path.name
    return data


LOADERS: dict[str, Callable[[Path], dict[str, Any]]] = {".txt": load_text, ".json": load_json}


def load_file(path: Path) -> Document | None:
    """Load and validate one policy file. On failure, log the file name and reason and return None."""
    if path.name == FAQ_FILE:
        logger.info("Skipped %s here: loaded separately by the FAQ cleaner", path.name)
        return None
    loader = LOADERS.get(path.suffix.lower())
    if loader is None:
        logger.info(
            "Skipped %s: unsupported file type '%s' (supported: %s)",
            path.name, path.suffix or "(none)", ", ".join(LOADERS),
        )
        return None
    try:
        return Document.model_validate(loader(path))
    except FileNotFoundError:
        logger.warning("Skipped %s: file not found", path.name)
    except json.JSONDecodeError as exc:
        logger.warning(
            "Skipped %s: malformed JSON at line %d, column %d (%s)",
            path.name, exc.lineno, exc.colno, exc.msg,
        )
    except UnicodeDecodeError:
        logger.warning("Skipped %s: file is not valid UTF-8 text", path.name)
    except OSError as exc:
        logger.warning("Skipped %s: cannot read file (%s)", path.name, exc.strerror)
    except LoaderError as exc:
        logger.warning("Skipped %s: %s", path.name, exc)
    except ValidationError as exc:
        problems = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors())
        logger.warning("Skipped %s: invalid document (%s)", path.name, problems)
    return None


def load_documents(folder: Path | None = None) -> list[Document]:
    """Load and validate every .txt and .json file in folder. Bad, invalid or unsupported files are skipped."""
    folder = folder or get_settings().data_dir
    try:
        paths: list[Path] = sorted(p for p in folder.iterdir() if p.is_file())
    except FileNotFoundError:
        logger.error("Data folder not found: %s", folder)
        return []
    documents: list[Document | None] = [load_file(path) for path in paths]
    return [doc for doc in documents if doc is not None]


def load_all_documents(folder: Path | None = None) -> list[Document]:
    """Load policy documents and cleaned FAQ entries together, so both are searchable."""
    folder = folder or get_settings().data_dir
    return load_documents(folder) + load_faq_documents(folder)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    docs = load_documents()
    dumped = [doc.model_dump(mode="json") for doc in docs]
    logger.info("Loaded %d document(s):\n%s", len(docs), json.dumps(dumped, indent=2))
