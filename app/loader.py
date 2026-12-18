"""Load policy files (.txt and .json) from the data folder into dictionaries."""

import json
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


class LoaderError(Exception):
    """Raised when a file is readable but its content is not a valid policy."""


def load_text(path: Path) -> dict:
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


def load_json(path: Path) -> dict:
    """Read a .json policy file (one JSON object) into a dictionary."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise LoaderError(f"expected a JSON object, got {type(data).__name__}")
    data["source"] = path.name
    return data


LOADERS = {".txt": load_text, ".json": load_json}


def load_file(path: Path) -> dict | None:
    """Load one policy file. On failure, log the file name and reason and return None."""
    loader = LOADERS.get(path.suffix.lower())
    if loader is None:
        logger.info(
            "Skipped %s: unsupported file type '%s' (supported: %s)",
            path.name, path.suffix or "(none)", ", ".join(LOADERS),
        )
        return None
    try:
        return loader(path)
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
    return None


def load_documents(folder: Path = DATA_DIR) -> list[dict]:
    """Load every .txt and .json file in folder. Bad or unsupported files are skipped."""
    try:
        paths = sorted(p for p in folder.iterdir() if p.is_file())
    except FileNotFoundError:
        logger.error("Data folder not found: %s", folder)
        return []
    documents = [load_file(path) for path in paths]
    return [doc for doc in documents if doc is not None]


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    docs = load_documents()
    logger.info("Loaded %d document(s):\n%s", len(docs), json.dumps(docs, indent=2))
