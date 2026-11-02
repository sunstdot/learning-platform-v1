"""从书籍与课程生成概念台账 concepts.json。

Usage:
    python scripts/build_concepts.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.concepts import build_ledger  # noqa: E402

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
BOOK_ID = "build-a-large-language-model-cn"


def main() -> None:
    book = json.load(open(os.path.join(DATA, "books", f"{BOOK_ID}.json"), encoding="utf-8"))
    course = json.load(open(os.path.join(DATA, "curriculum", "llm-course-original.json"), encoding="utf-8"))
    ledger = build_ledger(book, course)
    out = os.path.join(DATA, "curriculum", "concepts.json")
    json.dump(ledger, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"{len(ledger['concepts'])} concepts -> {out}")


if __name__ == "__main__":
    main()
