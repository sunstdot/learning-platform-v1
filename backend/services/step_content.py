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
QUOTE_MAX_LINES = 40  # 原书出处是一块可读原文，不是脚注；去重靠 chunk_id 唯一 + 文本相似度
RECALL_MAX_ENTRIES = 3
QUOTE_SIMILARITY_LIMIT = 0.5
# body 里必须有这一节：把抽象解释落到可对照的数字/形状/输入输出上。
EXAMPLE_HEADING = "## 一个具体例子"
# 这些名字光看字面猜不出含义，首次出现必须解释一句。只收高频且易误解的。
TERMS_NEEDING_EXPLANATION = (
    "ndim", "shape", "dtype", "requires_grad", "logits", "backward",
    "perplexity", "broadcasting", "广播",
)
# 术语 -> 台账里对应的概念名：台账用中文，代码用英文，名字直接比会对不上。
TERM_ALIASES = {
    "backward": "反向传播",
    "logits": "logits",
    "broadcasting": "广播机制",
    "广播": "广播机制",
    "requires_grad": "requires_grad",
    "ndim": "张量的概念",
    "shape": "张量的概念",
    "dtype": "张量的创建与属性",
}
# 目录树/树形对齐符号：这类行必须在 ``` 代码块里，否则 Markdown 折叠换行
TREE_CHARS = re.compile(r"[\u251c\u2514\u2502\u250c\u2510\u252c\u2534\u253c\u2500]")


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

    recall_entries = section.get("recall") or []
    # prompt 说了「最多 3 条」；模型不听话时这里必须拦住，否则臃肿的 recall 照样进缓存。
    if isinstance(recall_entries, list) and len(recall_entries) > RECALL_MAX_ENTRIES:
        errors.append(
            f"小节 {order} recall 写了 {len(recall_entries)} 条，超过上限 {RECALL_MAX_ENTRIES} 条："
            f"只留与本小节最相关的几条"
        )
    for recall in recall_entries:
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


def _validate_quote(order, section: dict, valid_chunk_ids: set[str] | None = None) -> list[str]:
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
    elif valid_chunk_ids is not None and chunk_id not in valid_chunk_ids:
        # 模型会凭记忆编 chunk_id：书里没有的话，前端 BookLocator 点开就是 404。
        errors.append(
            f"小节 {order} quote 的 chunk_id {chunk_id!r} 不在原书中，请改用候选片段里的 chunk_id"
        )
    return errors


def _taught_terms(ledger: dict | None, current_step: str | None = None) -> set[str]:
    """台账里早于当前 step 已经教过的概念名：这些不必在本节重新解释。"""
    if not ledger:
        return set()
    return {str(c.get("name", "")).lower() for c in ledger.get("concepts", []) if c.get("name")}


def _validate_body(order, section: dict, ledger: dict | None = None) -> list[str]:
    """body 必须带一个具体例子，且首次出现的术语要有解释。"""
    body = section.get("body")
    if not isinstance(body, str) or not body.strip():
        return [f"小节 {order} body 必须是非空字符串"]
    errors = []
    if EXAMPLE_HEADING not in body:
        errors.append(f"小节 {order} body 缺少「{EXAMPLE_HEADING}」小节：每个小节都要有一个可对照的具体例子")
    stray = _preformatted_outside_fence(body)
    if stray:
        errors.append(
            f"小节 {order} 有靠换行对齐的内容（目录树/命令行）没包在 ``` 代码块里：{stray!r}，"
            "Markdown 会把换行折叠成一行，必须整段放进 ``` 代码块"
        )
    unexplained = _unexplained_terms(body, ledger)
    if unexplained:
        errors.append(
            f"小节 {order} 这些术语第一次出现却没有解释：{', '.join(unexplained)}，"
            "请在使用前用一句人话说明它是什么"
        )
    return errors


def _unexplained_terms(body: str, ledger: dict | None = None) -> list[str]:
    """术语首次出现时，所在的那句话里必须有解释。

    只看光看字面猜不出含义的 API 名（ndim/shape/dtype 这类）。
    判定范围收窄到「该术语所在的那一句」：整段里随便有个「是」不能算解释，
    否则「标量是 0 维张量……查看 ndim」这种会被误判为已解释。
    代码块里的内容不参与判断——那是指令，不是讲解。
    """
    prose = re.sub(r"```.*?```", "", body, flags=re.DOTALL)
    taught = _taught_terms(ledger)
    hits: list[str] = []
    for term in TERMS_NEEDING_EXPLANATION:
        alias = TERM_ALIASES.get(term, term).lower()
        if term.lower() in taught or alias in taught:
            continue
        match = re.search(rf"`?{re.escape(term)}`?", prose)
        if not match:
            continue
        start = max(
            prose.rfind("。", 0, match.start()),
            prose.rfind("；", 0, match.start()),
            prose.rfind("\n", 0, match.start()),
        ) + 1
        end_candidates = [pos for pos in (prose.find("。", match.end()), prose.find("；", match.end()),
                                          prose.find("\n", match.end())) if pos != -1]
        sentence = prose[start:min(end_candidates) if end_candidates else len(prose)]
        if not re.search(r"(是|指|表示|意思|代表|就是|相当于|意味着|：|:)", sentence):
            hits.append(term)
    return hits


def _preformatted_outside_fence(body: str) -> str:
    """找出代码围栏之外、含树形符号的行：这类内容靠换行对齐，不进代码块就会被压成一行。"""
    in_fence = False
    for line in body.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if TREE_CHARS.search(line):
            return line.strip()[:60]
    return ""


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


def validate_section(
    section: dict,
    ledger: dict,
    current_step: str | None = None,
    valid_chunk_ids: set[str] | None = None,
) -> list[str]:
    if not isinstance(section, dict):
        return [f"小节 ? 必须是对象，实际是 {section!r}"]
    order = section.get("order", "?")
    errors = [f"小节 {order} 缺少字段 {key}" for key in REQUIRED_KEYS if key not in section]
    if errors:
        return errors

    errors.extend(_validate_body(order, section, ledger))
    errors.extend(_validate_concepts(order, section, ledger, current_step))
    errors.extend(_validate_visual_or_todo(order, section))
    errors.extend(_validate_quote(order, section, valid_chunk_ids))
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
    sections: list[dict],
    ledger: dict,
    current_step: str | None = None,
    valid_chunk_ids: set[str] | None = None,
) -> list[str]:
    """校验一个 step 的全部小节，并保证同一处的原书文字只出现一次。

    valid_chunk_ids 给出时（全书 chunk id 集合），quote 的 chunk_id 必须真实存在，
    防止模型编出书里没有的 chunk。不传则跳过，保持旧调用方兼容。
    """
    if not isinstance(sections, list) or not sections:
        return ["一个 step 至少要有一个小节"]

    errors: list[str] = []
    for section in sections:
        errors.extend(validate_section(section, ledger, current_step, valid_chunk_ids))
    errors.extend(_validate_no_duplicate_quotes(_quote_entries(sections)))
    return errors
