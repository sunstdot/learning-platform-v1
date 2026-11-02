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


SECTION_EXCERPT = 1200
NEIGHBOR_EXCERPT = 500
CHAPTER_FILE = re.compile(r"\.md$")


def _squash(text):
    """章节名比对前压掉空白：`附录A.PyTorch简介` 与 `附录A. PyTorch简介` 是同一章。"""
    return re.sub(r"\s+", "", text or "")


def section_refs(step):
    """`"5.章.md - 5.2 训练 LLM"` → `("5.章", "5.2 训练 LLM")`：章节文件名与小节标题。"""
    refs = []
    for ref in step.get("chapter_refs", []):
        chapter, _, title = ref.partition(" - ")
        chapter = _squash(CHAPTER_FILE.sub("", chapter))
        title = (title or ref).strip()
        if chapter or title:
            refs.append((chapter, title))
    return refs


def _in_section(heading, title):
    """标题属于该小节：同名，或以「5.2 」开头的子标题（5.2.1 等）。"""
    return bool(title) and (heading == title or heading.startswith(title + " "))


def _is_chapter(chunk):
    """章节文件头（`5.xxx.md`、`附录D.xxx.md`）：空正文，仅用于起一章。"""
    return (CHAPTER_FILE.search(chunk.get("heading") or "")
            and str(chunk.get("level")) == "1")


def _chapter_of(book):
    """chunk id → 所属章标题。

    书里的 `chapter_path` 不可靠（Listing 会把父路径顶掉），
    改按文件顺序：以 `.md` 结尾的 level 1 块是章边界，其后的块都归这一章。
    """
    owners = {}
    chapter = ""
    for chunk in book.get("chunks", []):
        heading = (chunk.get("heading") or "").strip()
        if _is_chapter(chunk):
            chapter = _squash(CHAPTER_FILE.sub("", heading))
        owners[chunk.get("id")] = chapter
    return owners


def chunk_scope(step, book):
    """候选 chunk 与截断长度：小节本身（含子标题、Listing）最多，同章其余块作补充。

    只按小节标题精确匹配时，一个 step 往往只剩一两个 chunk，
    而「同一 step 内 chunk_id 不得重复」要求候选数多于小节数，
    所以把 chapter_refs 里的章节文件也展开：同章的其它块以更短的摘录进候选池。
    空正文的块一律丢掉：它们给不出可引用的原文，只会让多个小节抢同一个 chunk。
    """
    refs = section_refs(step)
    if not refs:
        return []
    chapters = _chapter_of(book)
    scope = []
    for chunk in book.get("chunks", []):
        if not (chunk.get("content") or "").strip():
            continue
        heading = (chunk.get("heading") or "").strip()
        chapter = chapters.get(chunk.get("id"), "")
        limit = 0
        for ref, title in refs:
            if ref and chapter != ref:
                continue
            # 只有章节文件的引用（「附录C.习题解答.md」）等于引用整章。
            if _in_section(heading, title) or title == ref:
                limit = max(limit, SECTION_EXCERPT)
            elif limit == 0:
                limit = NEIGHBOR_EXCERPT
        if limit:
            scope.append((chunk, limit))
    return scope


def chunks_for(step, book):
    return [chunk for chunk, _ in chunk_scope(step, book)]


def chunks_text(step, book):
    return "\n\n".join(
        f"[{chunk['id']}] {chunk['heading']}\n{chunk['content'].strip()[:limit]}"
        for chunk, limit in chunk_scope(step, book)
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
    visual_errors = []
    for section in original["lessons"][step_id]["action_steps"]:
        system, user = get_section_prompt(step, section, learned, text)
        if dry_run:
            print(f"--- 小节 {section['order']} prompt {len(system) + len(user)} chars")
            continue
        payload = _parse_payload(chat([{"role": "user", "content": user}], system_prompt=system),
                                section["order"])
        # 本阶段 visual 恒为 null。校验器接受「visual 合法 + todo 为空」，
        # 所以这里必须自己拒掉，否则人工补齐前的占位演示会混进缓存。
        if payload.get("visual") is not None:
            visual_errors.append(
                f"小节 {section['order']} visual 必须为 null，实际是 "
                f"{json.dumps(payload['visual'], ensure_ascii=False)[:120]}"
            )
        # 只补 order/action，其余字段（quote 的 chunk_id/text 等）原样保留。
        payload.update(order=section["order"], action=section["action"])
        sections.append(payload)
        print(f"小节 {section['order']} ok")

    if dry_run:
        return 0

    errors = visual_errors + validate_step_content(sections, ledger, current_step=step_id)
    if errors:
        print("校验失败，未写入缓存：")
        print("\n".join(_conflict_report(sections, errors)))
        return 1
    path = save_step_v4(step_id, sections, data_dir)
    print(f"已写入 {path}，{len(sections)} 个小节")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
