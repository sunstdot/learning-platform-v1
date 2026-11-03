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
from services.step_content import validate_section, validate_step_content  # noqa: E402

BOOK_ID = "build-a-large-language-model-cn"
DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
QUOTE_PREVIEW = 40
SECTION_ATTEMPTS = 3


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


CHAPTER_OPENING = "本章涵盖以下内容"
ANCHOR_LINK = re.compile(r"\]\(#")


def _is_chapter_opening(chunk, chapter):
    """章首导览块：标题就是章名本身（`5.在无标记数据集上进行预训练`）。

    这类块的正文只有「本章涵盖以下内容：…」或一串 `- [5.1 …](#51-…)` 小节链接，
    没有任何解释性内容；被选作 quote 时引用的是目录，读者拿不到原文的证据。

    level 1、chapter_path 为空的块不能一刀切：本书 104 个 level-1 块全部满足这两条，
    其中 96 个是正文段落与 Listing，砍掉它们就没原文可引了。所以再加内容判据 ——
    正文以导览语开头，或以锚点链接开头。附录 E 的章首（「本附录介绍低秩适应…」）
    是正常段落，判据不认它，照常可引。
    """
    if str(chunk.get("level")) != "1" or chunk.get("chapter_path"):
        return False
    if not chapter or _squash(chunk.get("heading") or "") != chapter:
        return False
    content = (chunk.get("content") or "").strip()
    first_line = content.splitlines()[0].strip() if content else ""
    return content.startswith(CHAPTER_OPENING) or bool(ANCHOR_LINK.search(first_line))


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


def chunk_scope(step, book, exclude=None):
    """候选 chunk 与截断长度：小节本身（含子标题、Listing）最多，同章其余块作补充。

    只按小节标题精确匹配时，一个 step 往往只剩一两个 chunk，
    而「同一 step 内 chunk_id 不得重复」要求候选数多于小节数，
    所以把 chapter_refs 里的章节文件也展开：同章的其它块以更短的摘录进候选池。
    空正文的块一律丢掉：它们给不出可引用的原文，只会让多个小节抢同一个 chunk。
    章首目录块（见 _is_chapter_opening）同样丢掉：它给的是本章目录，不是可引用的解释。
    exclude 里的 chunk id 已被前面小节引用，直接从候选池剔掉，
    模型看不到它就不会再选，比事后校验报错再重试省一轮。
    """
    refs = section_refs(step)
    if not refs:
        return []
    excluded = set(exclude or ())
    chapters = _chapter_of(book)
    scope = []
    for chunk in book.get("chunks", []):
        if chunk.get("id") in excluded:
            continue
        if not (chunk.get("content") or "").strip():
            continue
        heading = (chunk.get("heading") or "").strip()
        chapter = chapters.get(chunk.get("id"), "")
        if _is_chapter_opening(chunk, chapter):
            continue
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


def chunks_for(step, book, exclude=None):
    return [chunk for chunk, _ in chunk_scope(step, book, exclude)]


def chunks_text(step, book, exclude=None):
    return "\n\n".join(
        f"[{chunk['id']}] {chunk['heading']}\n{chunk['content'].strip()[:limit]}"
        for chunk, limit in chunk_scope(step, book, exclude)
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
    """Parse one section's response → (payload, error)；坏 JSON 也走重试，不直接退出。"""
    text = (raw or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```[^\n]*\n?", "", text).removesuffix("```").strip()
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as error:
        return None, f"小节 {order} 返回的不是合法 JSON（{error}）：{(raw or '')[:200]}"
    if not isinstance(payload, dict):
        return None, f"小节 {order} 返回的 JSON 不是对象：{(raw or '')[:200]}"
    return payload, None


def allowed_new_concepts(step_id, ledger):
    """台账里 first_step 正好是这一步的概念：new_concepts 的封闭清单。"""
    return [{"id": concept.get("id", ""), "name": concept.get("name", "")}
            for concept in ledger.get("concepts", []) if concept.get("first_step") == step_id]


def used_chunks(sections):
    """已接受小节 quote 里的 chunk_id，后续小节的候选池要剔掉它们。"""
    used = set()
    for section in sections:
        quote = section.get("quote") if isinstance(section, dict) else None
        chunk_id = quote.get("chunk_id") if isinstance(quote, dict) else None
        if isinstance(chunk_id, str) and chunk_id.strip():
            used.add(chunk_id)
    return used


def introduced_concepts(sections):
    """已接受小节真正写进 new_concepts 的概念 id。"""
    introduced = set()
    for section in sections:
        concepts = section.get("new_concepts") if isinstance(section, dict) else None
        for concept in concepts or []:
            if not isinstance(concept, dict):
                continue
            concept_id = concept.get("id")
            if isinstance(concept_id, str) and concept_id.strip():
                introduced.add(concept_id)
    return introduced


def remaining_allowed(allowed, sections):
    """封闭清单减去已用掉的概念：同一个概念只许一个小节「首次引入」。

    清单给的是整步的 5 个概念，若每个小节都拿到同一份，模型会在多个小节里
    反复挑同一个概念；按已接受小节逐个剔除后，后面的小节只剩真正没讲过的。
    剔空了就是空清单，prompt 会明说本小节不引入新概念。
    """
    used = introduced_concepts(sections)
    return [concept for concept in allowed if concept.get("id") not in used]


def book_chunk_ids(book):
    """全书真实存在的 chunk id。校验 quote 时要求 chunk_id 落在这里，防止模型凭空编造。"""
    return {chunk.get("id") for chunk in book.get("chunks", []) if chunk.get("id")}


def section_errors(payload, accepted, ledger, step_id, valid_chunk_ids=None):
    """单个小节的即时校验：字段/概念/quote，加上与已接受小节的 chunk 重复与引文相似。

    已接受的小节彼此之间已经两两校验过，所以把它们和新小节一起过一遍
    validate_step_content，报出来的错误必然都牵涉新小节。
    valid_chunk_ids 是全书 chunk id 集合：给了就要求 quote.chunk_id 真实存在。
    """
    errors = []
    # 本阶段 visual 恒为 null。校验器接受「visual 合法 + todo 为空」，
    # 所以这里必须自己拒掉，否则人工补齐前的占位演示会混进缓存。
    if payload.get("visual") is not None:
        errors.append(
            f"小节 {payload.get('order')} visual 必须为 null，实际是 "
            f"{json.dumps(payload['visual'], ensure_ascii=False)[:120]}"
        )
    errors.extend(validate_section(payload, ledger, current_step=step_id,
                                   valid_chunk_ids=valid_chunk_ids))
    quote = payload.get("quote")
    chunk_id = quote.get("chunk_id") if isinstance(quote, dict) else None
    if isinstance(chunk_id, str) and chunk_id in used_chunks(accepted):
        owners = [section.get("order") for section in accepted
                  if isinstance(section.get("quote"), dict) and section["quote"].get("chunk_id") == chunk_id]
        errors.append(
            f"小节 {' 与 小节 '.join(str(order) for order in [*owners, payload.get('order')])} "
            f"引用了同一个原书 chunk {chunk_id}，请改用候选片段里其它 chunk"
        )
    # chunk 重复上面已报；这里只补引文相似度（validate_section 的错误已在上面收过）。
    for error in validate_step_content([*accepted, payload], ledger, current_step=step_id,
                                       valid_chunk_ids=valid_chunk_ids):
        if "过于相似" in error and error not in errors:
            errors.append(error)
    return errors


def _retry_message(user, errors):
    listed = "\n".join(f"- {error}" for error in errors)
    return f"{user}\n\n上一次输出未通过校验，错误如下：\n{listed}\n请修正后重新输出完整 JSON。"


def generate_section(step, section, learned, allowed, book, accepted, ledger, step_id):
    """生成一个小节；未通过即时校验就带上错误重试，最多 SECTION_ATTEMPTS 次。

    allowed 是整步的封闭清单，这里按已接受小节剔掉用过的再进 prompt：
    同一个概念只允许被一个小节首次引入。重试沿用同一份剩余清单，
    因为失败的那次没有写进 accepted，概念并没有被用掉。
    返回 (payload, errors)：errors 为空表示通过。
    """
    text = chunks_text(step, book, exclude=used_chunks(accepted))
    valid_chunk_ids = book_chunk_ids(book)
    system, user = get_section_prompt(step, section, learned, text,
                                      allowed_new=remaining_allowed(allowed, accepted))
    message, payload, errors = user, None, []
    for attempt in range(SECTION_ATTEMPTS):
        if attempt:
            print(f"小节 {section['order']} 第 {attempt + 1} 次尝试（上一次 {len(errors)} 条错误）")
            message = _retry_message(user, errors)
        payload, error = _parse_payload(chat([{"role": "user", "content": message}], system_prompt=system),
                                        section["order"])
        if payload is None:
            errors = [error]
            continue
        # 只补 order/action，其余字段（quote 的 chunk_id/text 等）原样保留。
        payload.update(order=section["order"], action=section["action"])
        errors = section_errors(payload, accepted, ledger, step_id, valid_chunk_ids)
        if not errors:
            return payload, []
    return payload, errors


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
    allowed = allowed_new_concepts(step_id, ledger)

    if dry_run:
        text = chunks_text(step, book)
        print(f"原书片段 {len(text)} chars，来自 {len(chunks_for(step, book))} 个 chunk")
        print(f"可新增概念 {len(allowed)} 个：{', '.join(concept['id'] for concept in allowed) or '（无）'}")
        # dry-run 不跑模型，不知道每个小节会引入哪些概念，所以每行给的是
        # 「这一步还没被前面小节用掉」的上限；小节 1 必定是整份清单。
        for section in original["lessons"][step_id]["action_steps"]:
            system, user = get_section_prompt(step, section, learned, text,
                                              allowed_new=remaining_allowed(allowed, []))
            print(f"--- 小节 {section['order']} prompt {len(system) + len(user)} chars")
        return 0

    sections = []
    for section in original["lessons"][step_id]["action_steps"]:
        payload, errors = generate_section(step, section, learned, allowed, book, sections, ledger, step_id)
        if errors:
            print(f"小节 {section['order']} 重试 {SECTION_ATTEMPTS} 次仍未通过校验，未写入缓存：")
            print("\n".join(_conflict_report([*sections, payload or {}], errors)))
            return 1
        sections.append(payload)
        print(f"小节 {section['order']} ok")

    errors = validate_step_content(sections, ledger, current_step=step_id,
                                   valid_chunk_ids=book_chunk_ids(book))
    if errors:
        print("校验失败，未写入缓存：")
        print("\n".join(_conflict_report(sections, errors)))
        return 1
    path = save_step_v4(step_id, sections, data_dir)
    print(f"已写入 {path}，{len(sections)} 个小节")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
