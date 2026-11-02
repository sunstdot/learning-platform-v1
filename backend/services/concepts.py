"""概念台账：全书概念的唯一来源，供去重、内联提示与可视化校验使用。"""
import json
import re
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[1] / "data"

SUFFIXES = ("优化器", "模型", "函数", "机制")


def _compact(name: str) -> str:
    """去掉空白并转小写，用于概念名在正文中的子串匹配。"""
    return re.sub(r"\s+", "", name or "").lower()


def normalize(name: str) -> str:
    """去掉空格、大小写与常见中文后缀，用于概念名匹配。

    后缀即整个名字时（如「优化器」）保留原样，避免归一化成空串而被丢弃。
    """
    text = _compact(name)
    for suffix in SUFFIXES:
        if text.endswith(suffix) and len(text) > len(suffix):
            text = text[: -len(suffix)]
    return text


def _match_keys(name: str) -> list[str]:
    """正文匹配键：优先原始名，再退回去掉后缀的名字。"""
    keys: list[str] = []
    for key in (_compact(name), normalize(name)):
        if key and key not in keys:
            keys.append(key)
    return keys


def _split_sentences(text: str) -> list[str]:
    """按句末标点、空行切句；不在 A.1.3 / torch.save / nn.Module 处切开。"""
    parts = re.split(r"(?<=[。！？])|\n\n|(?<=[.!?])\s+(?=[A-Z一-鿿])", text)
    return [part.strip() for part in parts if part and part.strip()]


def _looks_like_code(sentence: str) -> bool:
    """代码块、目录锚点、引用块与符号密度高的行都不算「书里的句子」。"""
    if "```" in sentence or "](#" in sentence or "**" in sentence:
        return True
    if re.match(r"[-+*]\s|>\s?|#", sentence.lstrip()):
        return True
    # 书中代码块带 #A–#H 行尾注释标记，出现即说明这是代码行
    if re.search(r"#[A-Z]\b", sentence):
        return True
    # 赋值 / 带下划线的属性调用（attn_scores.masked_fill_=）也是代码
    if re.search(r"[A-Za-z_]\w*\.[\w_]+=", sentence):
        return True
    compact = re.sub(r"\s+", "", sentence)
    if not compact:
        return True
    special = sum(compact.count(char) for char in "(){}[]=<>;")
    return special / len(compact) > 0.05


def _first_plain_sentence(key: str, text: str) -> str | None:
    for sentence in _split_sentences(text):
        if key not in _compact(sentence):
            continue
        if _looks_like_code(sentence):
            continue
        return sentence[:160]
    return None


def _first_sentence_mentioning(name: str, chunks: list[dict]) -> tuple[dict | None, str | None]:
    """全书第一处提到该概念的原句；找不到返回 (None, None)，不编造句子。"""
    for key in _match_keys(name):
        for chunk in chunks:
            text = chunk.get("content", "")
            if key not in _compact(text):
                continue
            hit = _first_plain_sentence(key, text)
            if hit:
                return chunk, hit
    return None, None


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
                    "plain": plain,
                    "book_ref": (
                        {"chunk_id": chunk["id"], "heading": chunk["heading"]}
                        if chunk is not None and plain is not None
                        else None
                    ),
                }
            )
    return {
        "book_id": book.get("book_id", ""),
        "step_order": [s["step_id"] for s in steps],
        "concepts": concepts,
    }


def load_ledger(book_id: str, data_dir: Path | None = None) -> dict:
    path = Path(data_dir or DATA_DIR) / "curriculum" / "concepts.json"
    ledger = json.loads(path.read_text(encoding="utf-8"))
    if book_id and ledger.get("book_id") != book_id:
        raise ValueError(
            f"概念台账 book_id 不匹配：期望 {book_id!r}，实际 {ledger.get('book_id')!r}（{path}）"
        )
    return ledger


def learned_before(step_id: str, ledger: dict) -> list[dict]:
    """首次出现严格早于 step_id 的概念；未知 step 视为全部已学。"""
    order = ledger.get("step_order") or []
    position = {sid: index for index, sid in enumerate(order)}
    if step_id not in position:
        return list(ledger.get("concepts", []))
    cutoff = position[step_id]
    learned: list[dict] = []
    for concept in ledger.get("concepts", []):
        index = position.get(concept.get("first_step"))
        if index is not None and index < cutoff:
            learned.append(concept)
    return learned


def find_concept(name: str, ledger: dict) -> dict | None:
    key = normalize(name)
    for concept in ledger.get("concepts", []):
        candidates = [concept["name"], *concept.get("aliases", [])]
        if any(normalize(candidate) == key for candidate in candidates):
            return concept
    return None
