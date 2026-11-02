"""概念台账：全书概念的唯一来源，供去重、内联提示与可视化校验使用。"""
import json
import re
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


def normalize(name: str) -> str:
    """去掉空格、大小写与常见中文后缀，用于概念名匹配。"""
    text = re.sub(r"\s+", "", name or "").lower()
    for suffix in ("优化器", "模型", "函数", "机制"):
        if text.endswith(suffix):
            text = text[: -len(suffix)]
    return text


def _first_sentence_mentioning(name: str, chunks: list[dict]) -> tuple[dict | None, str]:
    """全书第一处提到该概念的句子，用作 plain 与 book_ref。"""
    key = normalize(name)
    if not key:
        return None, ""
    for chunk in chunks:
        text = chunk.get("content", "")
        if key not in normalize(text):
            continue
        sentences = re.split(r"(?<=[。！？.!?])\s*", text)
        hit = next((s.strip() for s in sentences if key in normalize(s)), "")
        return chunk, hit[:160]
    return None, ""


def build_ledger(book: dict, course: dict) -> dict:
    steps = course.get("steps", [])
    chunks = book.get("chunks", [])
    concepts: list[dict] = []
    seen: set[str] = set()

    for step in steps:
        for raw in step.get("key_concepts", []):
            key = normalize(raw)
            if not key or key in seen:
                continue
            seen.add(key)
            chunk, plain = _first_sentence_mentioning(raw, chunks)
            concepts.append(
                {
                    "id": f"c_{key}",
                    "name": raw,
                    "aliases": [],
                    "first_step": step["step_id"],
                    "plain": plain or f"{raw}：书中未给出单句定义，见原书相关章节。",
                    "book_ref": {"chunk_id": chunk["id"], "heading": chunk["heading"]} if chunk else None,
                }
            )
    return {
        "book_id": book.get("book_id", ""),
        "step_order": [s["step_id"] for s in steps],
        "concepts": concepts,
    }


def load_ledger(book_id: str, data_dir: Path | None = None) -> dict:
    path = Path(data_dir or DATA_DIR) / "curriculum" / "concepts.json"
    return json.loads(path.read_text(encoding="utf-8"))


def learned_before(step_id: str, ledger: dict) -> list[dict]:
    """首次出现严格早于 step_id 的概念；未知 step 视为全部已学。"""
    order = ledger.get("step_order") or []
    if step_id not in order:
        return list(ledger.get("concepts", []))
    cutoff = order.index(step_id)
    return [c for c in ledger.get("concepts", []) if order.index(c["first_step"]) < cutoff]


def find_concept(name: str, ledger: dict) -> dict | None:
    key = normalize(name)
    for concept in ledger.get("concepts", []):
        candidates = [concept["name"], *concept.get("aliases", [])]
        if any(normalize(c) == key for c in candidates):
            return concept
    return None
