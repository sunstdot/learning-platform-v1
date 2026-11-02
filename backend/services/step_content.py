"""step_v4 小节结构校验：字段完整性、概念归属、跨小节去重。

本阶段 visual 恒为空、todo 必填；人工补齐 visual 后按同一套规则校验。
"""
import difflib
import re
from itertools import combinations

from services.concepts import find_concept
from services.visual_specs import validate_todo, validate_visual

# todo 不在必填键里：visual 与 todo 二选一，人工补齐 visual 后 todo 允许缺省。
REQUIRED_KEYS = ("order", "action", "body", "new_concepts", "recall", "observable", "verify")
QUOTE_MAX_LINES = 12
QUOTE_SIMILARITY_LIMIT = 0.5


def _compact(text) -> str:
    """引用文本比对前压掉空白：同一段代码缩进不同也不应漏网。"""
    return re.sub(r"\s+", " ", text).strip() if isinstance(text, str) else ""


def _validate_concepts(order, section: dict, ledger: dict, current_step: str | None) -> list[str]:
    errors: list[str] = []
    for concept in section.get("new_concepts") or []:
        if not isinstance(concept, dict):
            errors.append(f"小节 {order} new_concepts 项必须是对象，实际是 {concept!r}")
            continue
        name = concept.get("name")
        if not isinstance(name, str) or not name.strip():
            errors.append(f"小节 {order} new_concepts 项缺少字符串 name")
            continue
        found = find_concept(name, ledger)
        if not found or found.get("id") != concept.get("id"):
            errors.append(f"小节 {order} 概念 {name!r} 不在台账中")
            continue
        if current_step and found.get("first_step") != current_step:
            errors.append(
                f"小节 {order} 概念 {found['name']!r} 首次出现在 {found.get('first_step')}，应放进 recall"
            )
        plain = concept.get("plain")
        if not isinstance(plain, str) or not plain.strip():
            errors.append(f"小节 {order} 概念 {found['name']!r} 缺少 plain 解释")

    for recall in section.get("recall") or []:
        if not isinstance(recall, dict):
            errors.append(f"小节 {order} recall 项必须是对象，实际是 {recall!r}")
            continue
        if not (recall.get("id") or recall.get("name")):
            errors.append(f"小节 {order} recall 缺少概念引用")
        elif not (isinstance(recall.get("line"), str) and recall["line"].strip()):
            errors.append(f"小节 {order} recall 缺少一句话提醒")
    return errors


def _validate_visual_or_todo(order, section: dict) -> list[str]:
    """visual 与 todo 二选一：填了 visual 就校验参数并清空 todo，否则 todo 必填。

    visual 用 `is not None` 判断：`{}` 是「填了但没填对」，要报缺少 kind，
    而不是当成没填去要求 todo。
    """
    visual, todo = section.get("visual"), section.get("todo")
    if visual is not None:
        errors = [f"小节 {order} {error}" for error in validate_visual(visual)]
        if todo:
            errors.append(f"小节 {order} 已填 visual 时应清空 todo")
        return errors
    if not todo:
        return [f"小节 {order} 必须写 todo"]
    return [f"小节 {order} {error}" for error in validate_todo(todo)]


def _validate_quote(order, section: dict) -> list[str]:
    quote = section.get("quote")
    if not quote:
        return []
    if not isinstance(quote, dict):
        return [f"小节 {order} quote 必须是对象，实际是 {quote!r}"]
    errors: list[str] = []
    # text 必须是非空字符串：否则「同一 Step 内原书文字只出现一次」会被空文本绕过。
    text = quote.get("text")
    if not isinstance(text, str) or not text.strip():
        errors.append(f"小节 {order} quote.text 必须是非空字符串")
    elif len(text.splitlines()) > QUOTE_MAX_LINES:
        errors.append(f"小节 {order} quote 超过 {QUOTE_MAX_LINES} 行")
    chunk_id = quote.get("chunk_id")
    if not isinstance(chunk_id, str) or not chunk_id.strip():
        errors.append(f"小节 {order} quote 缺少 chunk_id")
    return errors


def _validate_verify(order, section: dict) -> list[str]:
    verify = section.get("verify")
    if not isinstance(verify, dict):
        return [f"小节 {order} verify 必须是对象，实际是 {verify!r}"]
    options = verify.get("options")
    answer = verify.get("answer")
    if not isinstance(options, list) or not options:
        return [f"小节 {order} verify.options 不能为空"]
    if not isinstance(answer, int) or isinstance(answer, bool) or not 0 <= answer < len(options):
        return [f"小节 {order} verify.answer 越界"]
    return []


def validate_section(section: dict, ledger: dict, current_step: str | None = None) -> list[str]:
    if not isinstance(section, dict):
        return [f"小节 ? 必须是对象，实际是 {section!r}"]
    order = section.get("order", "?")
    errors = [f"小节 {order} 缺少字段 {key}" for key in REQUIRED_KEYS if key not in section]
    if errors:
        return errors

    errors.extend(_validate_concepts(order, section, ledger, current_step))
    errors.extend(_validate_visual_or_todo(order, section))
    errors.extend(_validate_quote(order, section))
    errors.extend(_validate_verify(order, section))
    return errors


def _quote_entries(sections: list[dict]) -> list[tuple[object, dict]]:
    entries: list[tuple[object, dict]] = []
    for section in sections:
        quote = section.get("quote") if isinstance(section, dict) else None
        if isinstance(quote, dict):
            entries.append((section.get("order", "?"), quote))
    return entries


def _validate_no_duplicate_quotes(entries: list[tuple[object, dict]]) -> list[str]:
    errors: list[str] = []

    by_chunk: dict[str, list[object]] = {}
    for order, quote in entries:
        chunk_id = quote.get("chunk_id")
        # 非字符串 chunk_id 已在小节级报错，这里跳过，避免 dict 键不可哈希而中断去重。
        if isinstance(chunk_id, str) and chunk_id.strip():
            by_chunk.setdefault(chunk_id, []).append(order)
    for chunk_id, orders in by_chunk.items():
        if len(orders) > 1:
            where = " 与 ".join(f"小节 {order}" for order in orders)
            errors.append(f"{where} 引用了同一个原书 chunk {chunk_id}")

    for (order_a, quote_a), (order_b, quote_b) in combinations(entries, 2):
        text_a, text_b = _compact(quote_a.get("text")), _compact(quote_b.get("text"))
        if not text_a or not text_b:
            continue
        ratio = difflib.SequenceMatcher(None, text_a, text_b).ratio()
        if ratio >= QUOTE_SIMILARITY_LIMIT:
            errors.append(
                f"小节 {order_a} 与 小节 {order_b} 的原书引用过于相似（{ratio:.2f}）："
                f"{quote_a.get('chunk_id')} 与 {quote_b.get('chunk_id')}"
            )
    return errors


def validate_step_content(
    sections: list[dict], ledger: dict, current_step: str | None = None
) -> list[str]:
    """校验一个 step 的全部小节，并保证同一处的原书文字只出现一次。"""
    if not isinstance(sections, list) or not sections:
        return ["一个 step 至少要有一个小节"]

    errors: list[str] = []
    for section in sections:
        errors.extend(validate_section(section, ledger, current_step))
    errors.extend(_validate_no_duplicate_quotes(_quote_entries(sections)))
    return errors
