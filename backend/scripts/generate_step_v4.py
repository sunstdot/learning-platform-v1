"""为指定步骤逐小节生成 step_v4 内容。

Usage:
    python scripts/generate_step_v4.py step_17 [--dry-run]

--dry-run 只装配并打印 prompt，不调用 LLM、不读写缓存，用于检查 prompt 装配。
校验不通过时不写缓存，并列出每条错误、冲突的小节与对应的原书 chunk，
方便只重跑出问题的那几个小节。
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from prompts.step_content import get_section_prompt  # noqa: E402
from services.concepts import learned_before, load_ledger  # noqa: E402
from services.course_refinement import load_original, save_step_v4  # noqa: E402
from services.llm_client import chat  # noqa: E402
from services.step_content import validate_step_content  # noqa: E402

BOOK_ID = "build-a-large-language-model-cn"
DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
QUOTE_PREVIEW = 40


def chunks_for(step, book):
    """Book chunks that `chapter_refs` names and that actually carry text.

    A referenced chunk with an empty body gives the model nothing to quote and
    only invites several sections to fall back on the same chunk id, so it is
    dropped: the prompt then says there is no excerpt for this section.
    """
    headings = {ref.split(" - ")[-1].strip() for ref in step.get("chapter_refs", [])}
    return [
        chunk for chunk in book.get("chunks", [])
        if chunk.get("heading") in headings and (chunk.get("content") or "").strip()
    ]


def chunks_text(step, book):
    return "\n\n".join(
        f"[{chunk['id']}] {chunk['heading']}\n{chunk['content'].strip()[:1200]}"
        for chunk in chunks_for(step, book)
    )


def _preview(quote):
    text = re.sub(r"\s+", " ", quote.get("text") or "").strip()
    return text[:QUOTE_PREVIEW] + ("…" if len(text) > QUOTE_PREVIEW else "")


def _conflict_report(sections, errors):
    """Name the sections each error points at, plus who shares its chunk."""
    by_order = {section.get("order"): section for section in sections if isinstance(section, dict)}

    def describe(order):
        section = by_order.get(order) or {}
        quote = section.get("quote") or {}
        return (f"小节 {order} {section.get('action', '?')} → "
                f"{quote.get('chunk_id', '?')}「{_preview(quote)}」")

    lines = []
    involved = set()
    for error in errors:
        orders = sorted({int(order) for order in re.findall(r"小节 (\d+)", error)})
        involved.update(orders)
        # 跨小节冲突时把每个小节选的原书位置摊开，人才能判断该重跑哪几个。
        hint = f"（{'; '.join(describe(order) for order in orders)}）" if len(orders) > 1 else ""
        lines.append(f" - {error}{hint}")
    if involved:
        lines.append(f"涉及小节：{', '.join(str(order) for order in sorted(involved))}")
    return lines


def _parse_payload(raw, order):
    """Parse one section's response; fail with a readable message, not a traceback."""
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[^\n]*\n?", "", text).removesuffix("```").strip()
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as error:
        raise SystemExit(f"小节 {order} 返回的不是合法 JSON（{error}）：{raw[:200]}")
    if not isinstance(payload, dict):
        raise SystemExit(f"小节 {order} 返回的 JSON 不是对象：{raw[:200]}")
    return payload


def main(argv=None, data_dir=DATA):
    argv = list(sys.argv[1:] if argv is None else argv)
    dry_run = "--dry-run" in argv
    positional = [arg for arg in argv if not arg.startswith("--")]
    step_id = positional[0] if positional else "step_17"

    original = load_original(data_dir)
    with open(os.path.join(data_dir, "books", f"{BOOK_ID}.json"), encoding="utf-8") as handle:
        book = json.load(handle)
    ledger = load_ledger(BOOK_ID, data_dir)
    step = next((s for s in original["steps"] if s["step_id"] == step_id), None)
    if step is None:
        print(f"原课程中不存在 {step_id}")
        return 2
    learned = learned_before(step_id, ledger)
    text = chunks_text(step, book)
    if dry_run:
        print(f"原书片段 {len(text)} chars，来自 {len(chunks_for(step, book))} 个 chunk")

    sections = []
    for section in original["lessons"][step_id]["action_steps"]:
        system, user = get_section_prompt(step, section, learned, text)
        if dry_run:
            print(f"--- 小节 {section['order']} prompt {len(system) + len(user)} chars")
            continue
        payload = _parse_payload(chat([{"role": "user", "content": user}], system_prompt=system),
                                section["order"])
        # 只补 order/action，其余字段（visual 必须是 null、quote 的 chunk_id/text）原样保留。
        payload.update(order=section["order"], action=section["action"])
        sections.append(payload)
        print(f"小节 {section['order']} ok")

    if dry_run:
        return 0

    errors = validate_step_content(sections, ledger, current_step=step_id)
    if errors:
        print("校验失败，未写入缓存：")
        print("\n".join(_conflict_report(sections, errors)))
        return 1
    path = save_step_v4(step_id, sections, data_dir)
    print(f"已写入 {path}，{len(sections)} 个小节")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
