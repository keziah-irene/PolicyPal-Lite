"""Count files in the data/ folder, grouped by file extension."""

from collections import Counter
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def count_files(folder: Path) -> Counter[str]:
    """Return a count of files per extension in folder (not recursive)."""
    if not folder.is_dir():
        raise FileNotFoundError(f"Data folder not found: {folder}")
    return Counter(p.suffix.lower() or "(none)" for p in folder.iterdir() if p.is_file())


def main() -> None:
    counts = count_files(DATA_DIR)
    print(f"Folder: {DATA_DIR}")
    for ext, n in sorted(counts.items()):
        print(f"  {ext:<8} {n}")
    print(f"Total files: {sum(counts.values())}")


if __name__ == "__main__":
    main()
