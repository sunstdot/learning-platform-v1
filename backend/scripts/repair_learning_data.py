"""Repair legacy parsed-book hierarchy without calling an LLM.

Usage:
    PYTHONPATH=backend python backend/scripts/repair_learning_data.py \
        backend/data/books/build-a-large-language-model-cn.json
"""

import argparse
import json
import os
from pathlib import Path

from services.book_parser import repair_parsed_book


def repair_file(path: Path) -> tuple[int, int]:
    with path.open("r", encoding="utf-8") as source:
        book_data = json.load(source)

    before = len(book_data.get("chunks", []))
    repaired = repair_parsed_book(book_data)
    after = len(repaired.get("chunks", []))

    temp_path = path.with_suffix(path.suffix + ".tmp")
    with temp_path.open("w", encoding="utf-8") as target:
        json.dump(repaired, target, indent=2, ensure_ascii=False)
        target.write("\n")
    os.replace(temp_path, path)
    return before, after


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("book_json", type=Path)
    args = parser.parse_args()

    before, after = repair_file(args.book_json)
    print(f"Repaired {args.book_json}: {before} -> {after} chunks")


if __name__ == "__main__":
    main()
