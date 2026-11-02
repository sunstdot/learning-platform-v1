"""为已解析的 books/*.json 回填行号字段。

行号相对每个 md 源文件（书名 chunk 的 content 即该 md 全文）。已含 start_line 的
chunk 跳过，可重复运行。

Usage:
    python scripts/backfill_line_numbers.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.book_parser import split_markdown  # noqa: E402

BOOKS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "books")


def backfill(book: dict) -> tuple[int, int]:
    updated = skipped = 0
    current_md, current_lines = None, []
    for chunk in book.get("chunks", []):
        heading = chunk.get("heading", "")
        if heading.endswith(".md"):
            current_md, current_lines = heading, split_markdown(chunk.get("content", ""))
        if "start_line" in chunk or current_md is None:
            skipped += 1
            continue
        match = next((c for c in current_lines if c["heading"] == heading), None)
        if match is None:
            skipped += 1
            continue
        chunk.update(
            {k: match[k] for k in ("start_line", "end_line", "content_start_line", "content_end_line")}
        )
        updated += 1
    return updated, skipped


def main() -> None:
    for name in sorted(os.listdir(BOOKS_DIR)):
        if not name.endswith(".json"):
            continue
        path = os.path.join(BOOKS_DIR, name)
        with open(path, encoding="utf-8") as f:
            book = json.load(f)
        print(name, backfill(book))
        with open(path, "w", encoding="utf-8") as f:
            json.dump(book, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
