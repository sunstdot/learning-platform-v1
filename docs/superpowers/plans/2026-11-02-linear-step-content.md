# 线性步骤内容重构 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把每个步骤小节从「模板外壳 + 整段原书全文」改成「一条线性内容：一段新机制正文 + 一个演示或 TODO + 一处原书短引用 + 内联概念」，从源头消除跨小节重复。

**Architecture:** 分三层：数据层新增概念台账 `concepts.json`，为生成提供「已学过什么」；服务层新增 `step_content.py` 做 schema 校验与去重、`visual_specs.py` 做可视化枚举校验，新的生成脚本按小节逐个产出 `step_v4` 内容；前端把声明式 `visual` 映射到现有 `LearningVisual` 组件，用 `BookLocator` 替换 `SourceExcerpt`。

**Tech Stack:** Python 3.12 + FastAPI + unittest/pytest（后端）、React 18 + Ant Design（前端）

**Spec:** `docs/superpowers/specs/2026-11-02-linear-step-content-design.md`

## Global Constraints

- **不设篇幅预算**：`body` 没有字数上下限，只要求不复述已讲过的内容。
- **不折叠**：步骤内容区不得出现手风琴、展开箭头、档位切换、「显示答案」控件。
- **学习雷达不动**：`KnowledgePanel.jsx` 与 `learning_radar` 生成链路本次完全不改。
- **可视化一律先留 TODO**：生成端 `visual` 恒为 `null`，每个小节必须写 `todo`，含 `form`（`interactive` / `video` / `diagram` / `animation`）、`reason`、`suggestion`；不做自动演示生成。
- **原书文字只出现一次**：同一个 Step 内任意两个小节不得引用同一个 `chunk_id`。
- **不覆盖用户数据**：迁移时保留 `aiCache` 中的笔记、答案、已完成的讲解。
- 后端测试用 `cd backend && python3 -m pytest tests/ -q` 运行，全部用例必须通过后才能提交。

---

## 文件结构

| 文件 | 职责 |
|---|---|
| `backend/services/book_parser.py`（改） | `split_markdown()` 补写 `start_line` / `end_line` |
| `backend/scripts/backfill_line_numbers.py`（新） | 给已解析的 `books/*.json` 回填行号 |
| `backend/services/concepts.py`（新） | 概念台账的读取、按步骤过滤「已学概念」、按名称查概念 |
| `backend/scripts/build_concepts.py`（新） | 从 `books/*.json` + `llm-course-original.json` 生成 `concepts.json` |
| `backend/services/visual_specs.py`（新） | `VISUAL_KINDS` 枚举、`TODO_FORMS` 枚举与各自的校验 |
| `backend/services/step_content.py`（新） | `step_v4` 小节结构、`validate_step_content()`、去重规则 |
| `backend/prompts/step_content.py`（新） | 逐小节生成 `step_v4` 的 prompt（可视化一律留 todo） |
| `backend/scripts/generate_step_v4.py`（新） | 生成指定 step 的 `step_v4` 并写入缓存 |
| `frontend/src/components/StepVisual.jsx`（新） | `visual` 非空时按 `kind` 查表渲染；为空时渲染 TODO 卡 |
| `frontend/src/components/TodoCard.jsx`（新） | 展示 `todo.form` / `reason` / `suggestion` |
| `frontend/src/components/BookLocator.jsx`（新） | 原书定位 + ≤12 行引用 |
| `frontend/src/components/ActionContent.jsx`（改） | 新结构渲染；删除 `SourceExcerpt` 与折叠入口 |
| `frontend/src/components/StepActionPanel.jsx`（改） | 删除 `KnowledgeMapSection` 与 `RelatedReading` 的调用 |

---

### Task 1: 原书 chunk 记录行号

**Files:**
- Modify: `backend/services/book_parser.py:13-64`
- Create: `backend/scripts/backfill_line_numbers.py`
- Test: `backend/tests/test_book_parser_lines.py`

**Interfaces:**
- Consumes: 无
- Produces: `split_markdown(content: str) -> list[dict]`，每个 chunk 新增两个键：`start_line: int`、`end_line: int`（1-based，闭区间，覆盖标题行到内容最后一行）

- [ ] **Step 1: 写失败的测试**

```python
# backend/tests/test_book_parser_lines.py
import unittest

from services.book_parser import split_markdown


class MarkdownLineTests(unittest.TestCase):
    def test_chunk_records_inclusive_line_range(self):
        text = "# 第一章\n第一段\n\n## 1.1 小节\n第二段\n第三段\n"
        chunks = split_markdown(text)
        self.assertEqual(len(chunks), 2)
        self.assertEqual((chunks[0]["start_line"], chunks[0]["end_line"]), (1, 3))
        self.assertEqual((chunks[1]["start_line"], chunks[1]["end_line"]), (4, 6))

    def test_content_line_range_excludes_heading_line(self):
        text = "## 标题\n正文第一行\n正文第二行\n"
        chunk = split_markdown(text)[0]
        self.assertEqual(chunk["content_start_line"], 2)
        self.assertEqual(chunk["content_end_line"], 3)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd backend && python3 -m pytest tests/test_book_parser_lines.py -q`
Expected: FAIL，`KeyError: 'start_line'`

- [ ] **Step 3: 实现行号记录**

在 `split_markdown()` 里，用 `match.start()` 换算行号。标题行的行号是 `content.count("\n", 0, match.start()) + 1`；chunk 的最后一行是下一个标题前最后一个非空行。改动如下（替换函数体内 `chunk_content = ...` 到 `chunks.append(...)` 之间）：

```python
        content_start = match.end()
        content_end = matches[idx + 1].start() if idx + 1 < len(matches) else len(content)
        chunk_content = content[content_start:content_end].strip()

        heading_line = content.count("\n", 0, match.start()) + 1
        content_start_line = content.count("\n", 0, content_start) + 1
        # 最后一行内容的下标：去掉尾部空白后最后一个非空字符所在行
        last_char = content_end
        while last_char > content_start and content[last_char - 1] in " \t\n":
            last_char -= 1
        content_end_line = content.count("\n", 0, last_char) + 1 if last_char > content_start else content_start_line
        end_line = content.count("\n", 0, matches[idx + 1].start()) + 1 if idx + 1 < len(matches) else content.count("\n") + 1
```

并把 append 的字典扩成：

```python
        chunks.append(
            {
                "id": chunk_id,
                "heading": heading_text,
                "level": level,
                "chapter_path": chapter_path,
                "content": chunk_content,
                "content_type": "concept",
                "start_line": heading_line,
                "end_line": end_line,
                "content_start_line": content_start_line,
                "content_end_line": content_end_line,
            }
        )
```

同时给「没有标题」的兜底分支（`if not matches`）也补上 `"start_line": 1, "end_line": len(content.splitlines()), "content_start_line": 1, "content_end_line": len(content.splitlines())`。

- [ ] **Step 4: 运行测试确认通过**

Run: `cd backend && python3 -m pytest tests/test_book_parser_lines.py -q`
Expected: PASS（2 passed）

- [ ] **Step 5: 写回填脚本**

```python
# backend/scripts/backfill_line_numbers.py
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
        chunk.update({k: match[k] for k in ("start_line", "end_line", "content_start_line", "content_end_line")})
        updated += 1
    return updated, skipped


def main() -> None:
    for name in sorted(os.listdir(BOOKS_DIR)):
        if not name.endswith(".json"):
            continue
        path = os.path.join(BOOKS_DIR, name)
        book = json.load(open(path, encoding="utf-8"))
        print(name, backfill(book))
        json.dump(book, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
```

- [ ] **Step 6: 给回填脚本写测试**

```python
# backend/tests/test_backfill_line_numbers.py
import unittest

from scripts import backfill_line_numbers as script


class BackfillTests(unittest.TestCase):
    def test_skips_chunks_that_already_have_lines(self):
        book = {"chunks": [{"id": "c1", "heading": "1.1", "start_line": 3}]}
        self.assertEqual(script.backfill(book), (0, 1))

    def test_fills_lines_for_chunk_under_md_heading(self):
        book = {"chunks": [
            {"id": "c0", "heading": "1.md", "content": "# 一\n正文\n"},
            {"id": "c1", "heading": "一", "content": "正文"},
        ]}
        updated, skipped = script.backfill(book)
        self.assertEqual((updated, skipped), (1, 1))
        self.assertEqual(book["chunks"][1]["start_line"], 1)


if __name__ == "__main__":
    unittest.main()
```

为保证 `from scripts import ...` 可用，在 `backend/tests/` 目录下无需额外配置（`backend` 已在 `sys.path`，`scripts` 是包目录时才能导入）。因此同一 Step 里补一个空文件 `backend/scripts/__init__.py`。

- [ ] **Step 7: 运行全部后端测试**

Run: `cd backend && python3 -m pytest tests/ -q`
Expected: 全部 PASS

- [ ] **Step 8: 提交**

```bash
git add backend/services/book_parser.py backend/scripts/backfill_line_numbers.py backend/scripts/__init__.py backend/tests/test_book_parser_lines.py backend/tests/test_backfill_line_numbers.py
git commit -m "feat: 原书 chunk 记录行号，支持精确定位引用"
```

---

### Task 2: 概念台账

**Files:**
- Create: `backend/services/concepts.py`
- Create: `backend/scripts/build_concepts.py`
- Create: `backend/data/curriculum/concepts.json`（脚本产物，纳入版本库）
- Test: `backend/tests/test_concepts.py`

**Interfaces:**
- Consumes: `llm-course-original.json` 的 `steps[].key_concepts`、`books/<book_id>.json` 的 `chunks[]`
- Produces:
  - `build_ledger(book: dict, course: dict) -> dict`，返回 `{"book_id": str, "step_order": list[str], "concepts": list[dict]}`
  - `load_ledger(book_id: str, data_dir: Path | None = None) -> dict`
  - `learned_before(step_id: str, ledger: dict) -> list[dict]`，返回首次出现严格早于 `step_id` 的概念（按 `step_order` 比较；`step_id` 不在 `step_order` 中时返回全部）
  - `find_concept(name: str, ledger: dict) -> dict | None`
  - 概念条目结构：`{"id", "name", "aliases", "first_step", "plain", "book_ref": {"chunk_id", "heading"}}`（`book_ref` 与 `plain` 来自全书第一处提到该概念的句子；没有命中时为 `None`）

- [ ] **Step 1: 写失败的测试**

```python
# backend/tests/test_concepts.py
import unittest

from services.concepts import build_ledger, learned_before, find_concept

BOOK = {"book_id": "b", "chunks": [
    {"id": "chunk_001", "heading": "1.1 前向", "content": "前向传播把输入变成 logits。"},
    {"id": "chunk_002", "heading": "5.2 训练 LLM", "content": "AdamW 是 Adam 的权重衰减修正版。"},
]}
COURSE = {"steps": [
    {"step_id": "step_1", "key_concepts": ["前向传播"]},
    {"step_id": "step_2", "key_concepts": ["AdamW 优化器"]},
]}


class LedgerTests(unittest.TestCase):
    def test_first_step_taken_from_key_concepts(self):
        ledger = build_ledger(BOOK, COURSE)
        adamw = find_concept("AdamW", ledger)
        self.assertEqual(adamw["first_step"], "step_2")
        self.assertEqual(adamw["book_ref"]["chunk_id"], "chunk_002")

    def test_concept_name_normalized_and_aliased(self):
        ledger = build_ledger(BOOK, COURSE)
        self.assertIsNotNone(find_concept("AdamW优化器", ledger))
        self.assertIsNotNone(find_concept("adamw", ledger))

    def test_learned_before_excludes_current_step(self):
        ledger = build_ledger(BOOK, COURSE)
        self.assertEqual([c["name"] for c in learned_before("step_2", ledger)], ["前向传播"])
        self.assertEqual(learned_before("step_1", ledger), [])

    def test_unknown_step_treats_everything_as_learned(self):
        ledger = build_ledger(BOOK, COURSE)
        self.assertEqual(len(learned_before("step_99", ledger)), 2)

    def test_book_ref_is_none_when_no_chunk_mentions_the_concept(self):
        course = {"steps": [{"step_id": "step_1", "key_concepts": ["不存在的概念"]}]}
        self.assertIsNone(build_ledger(BOOK, course)["concepts"][0]["book_ref"])

    def test_plain_is_a_real_sentence_from_the_book(self):
        ledger = build_ledger(BOOK, COURSE)
        self.assertIn("权重衰减", find_concept("AdamW", ledger)["plain"])


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd backend && python3 -m pytest tests/test_concepts.py -q`
Expected: FAIL，`ModuleNotFoundError: No module named 'services.concepts'`

- [ ] **Step 3: 实现 `concepts.py`**

```python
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
```

- [ ] **Step 4: 运行测试确认通过**

Run: `cd backend && python3 -m pytest tests/test_concepts.py -q`
Expected: PASS（6 passed）

- [ ] **Step 5: 写生成脚本**

```python
# backend/scripts/build_concepts.py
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
```

- [ ] **Step 6: 生成真实台账并抽查**

Run: `cd backend && python3 scripts/build_concepts.py && python3 -c "import json;d=json.load(open('data/curriculum/concepts.json'));print(len(d['concepts']));print(d['concepts'][:3])"`
Expected: 输出概念条数（应在 50 条以上），前 3 条含 `first_step`、`plain`、`book_ref`

- [ ] **Step 7: 提交**

```bash
git add backend/services/concepts.py backend/scripts/build_concepts.py backend/data/curriculum/concepts.json backend/tests/test_concepts.py
git commit -m "feat: 新增全书概念台账"
```

---

### Task 3: 可视化枚举与 TODO 形态校验

**Files:**
- Create: `backend/services/visual_specs.py`
- Test: `backend/tests/test_visual_specs.py`

**Interfaces:**
- Consumes: 无
- Produces:
  - `VISUAL_KINDS: dict[str, set[str]]` — kind 到必填参数名的映射（本阶段不生成，供将来人工补齐时校验）
  - `TODO_FORMS: set[str] = {"interactive", "video", "diagram", "animation"}`
  - `validate_visual(visual: dict) -> list[str]` — 返回错误列表，空列表表示合法
  - `validate_todo(todo: dict) -> list[str]` — 校验 `form` 合法、`reason` 非空

- [ ] **Step 1: 写失败的测试**

```python
# backend/tests/test_visual_specs.py
import unittest

from services.visual_specs import TODO_FORMS, VISUAL_KINDS, validate_todo, validate_visual


class VisualSpecTests(unittest.TestCase):
    def test_known_kind_with_required_params_passes(self):
        self.assertEqual(validate_visual({"kind": "state_compare", "params": {"steps": ["a", "b"]}}), [])

    def test_unknown_kind_is_rejected(self):
        self.assertTrue(validate_visual({"kind": "make_it_pretty", "params": {}}))

    def test_missing_required_param_is_rejected(self):
        self.assertTrue(validate_visual({"kind": "state_compare", "params": {}}))

    def test_todo_accepts_all_four_forms(self):
        for form in TODO_FORMS:
            self.assertEqual(validate_todo({"form": form, "reason": "需要演示", "suggestion": ""}), [])

    def test_todo_rejects_unknown_form(self):
        self.assertTrue(validate_todo({"form": "audio", "reason": "x", "suggestion": ""}))

    def test_todo_requires_reason(self):
        self.assertTrue(validate_todo({"form": "interactive", "suggestion": "x"}))

    def test_all_kinds_have_at_least_one_param(self):
        self.assertTrue(all(params for params in VISUAL_KINDS.values()))


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd backend && python3 -m pytest tests/test_visual_specs.py -q`
Expected: FAIL，`ModuleNotFoundError`

- [ ] **Step 3: 实现 `visual_specs.py`**

```python
"""可视化与 TODO 的枚举和校验。

本阶段生成端不产出 visual，全部写 todo；VISUAL_KINDS 保留给人工补齐时校验。
"""
VISUAL_KINDS: dict[str, set[str]] = {
    "shape_transform": {"shapes"},      # tensor / model / heads
    "data_flow": {"stages"},            # pipeline / window
    "state_compare": {"steps"},         # training / debugging / checkpoint
    "param_sweep": {"param", "range"},  # optimization / sampling
    "sequence_step": {"sequence"},      # attention / instruction
    "curve": {"series"},                # evaluation / lossAverage
    "metrics": {"labels"},              # classificationMetrics
    "tokens": {"text"},                 # Tokenization
}

# interactive: 手动点击/拖拽；video: 视频；diagram: 静态图解；animation: 自动播放动画
TODO_FORMS = {"interactive", "video", "diagram", "animation"}


def validate_visual(visual: dict) -> list[str]:
    kind = (visual or {}).get("kind")
    if kind not in VISUAL_KINDS:
        return [f"未知的 visual.kind: {kind!r}"]
    params = (visual or {}).get("params") or {}
    if not isinstance(params, dict):
        return ["visual.params 必须是对象"]
    missing = VISUAL_KINDS[kind] - set(params)
    if missing:
        return [f"{kind} 缺少参数: {', '.join(sorted(missing))}"]
    return []


def validate_todo(todo: dict) -> list[str]:
    form = (todo or {}).get("form")
    errors: list[str] = []
    if form not in TODO_FORMS:
        errors.append(f"todo.form 必须是 {sorted(TODO_FORMS)} 之一，实际是 {form!r}")
    if not (todo or {}).get("reason", "").strip():
        errors.append("todo.reason 不能为空")
    return errors
```

- [ ] **Step 4: 运行测试确认通过**

Run: `cd backend && python3 -m pytest tests/test_visual_specs.py -q`
Expected: PASS（7 passed）

- [ ] **Step 5: 提交**

```bash
git add backend/services/visual_specs.py backend/tests/test_visual_specs.py
git commit -m "feat: 声明式可视化枚举与参数校验"
```

---

### Task 4: 小节结构校验与去重

**Files:**
- Create: `backend/services/step_content.py`
- Test: `backend/tests/test_step_content.py`

**Interfaces:**
- Consumes: `services.visual_specs.validate_visual` / `validate_todo`、`services.concepts.find_concept`
- Produces:
  - `REQUIRED_KEYS = ("order", "action", "body", "new_concepts", "recall", "observable", "verify", "todo")`
  - `validate_section(section: dict, ledger: dict, current_step: str | None = None) -> list[str]`
  - `validate_step_content(sections: list[dict], ledger: dict, current_step: str | None = None) -> list[str]` — 校验单节 + 跨节去重（`quote.chunk_id` 唯一、`quote.text` 两两相似度 < 0.5）
  - 错误字符串统一以 `小节 {order}` 开头，便于定位

- [ ] **Step 1: 写失败的测试**

```python
# backend/tests/test_step_content.py
import unittest

from services.step_content import validate_section, validate_step_content

LEDGER = {
    "step_order": ["step_1", "step_2"],
    "concepts": [
        {"id": "c_adamw", "name": "AdamW", "aliases": [], "first_step": "step_1", "plain": "x", "book_ref": None},
        {"id": "c_梯度清零", "name": "梯度清零", "aliases": [], "first_step": "step_2", "plain": "y", "book_ref": None},
    ],
}


def section(order=1, **overrides):
    base = {
        "order": order,
        "action": "实现主循环",
        "body": "本小节把前面准备好的组件串成一次参数更新。",
        "new_concepts": [{"id": "c_梯度清零", "name": "梯度清零", "plain": "每批开始前把梯度归零。"}],
        "recall": [{"id": "c_adamw", "line": "AdamW 已在前面讲过。"}],
        "visual": None,
        "todo": {"form": "interactive", "reason": "需要看到梯度在 zero_grad 前后变化", "suggestion": "四个按钮模拟一次更新"},
        "quote": {"chunk_id": "chunk_001", "line_range": [12, 18], "text": "optimizer.zero_grad()"},
        "observable": "参数发生变化。",
        "verify": {"question": "q", "options": ["a", "b"], "answer": 0, "explanation": "e"},
    }
    base.update(overrides)
    return base


class SectionTests(unittest.TestCase):
    def test_valid_section_has_no_errors(self):
        self.assertEqual(validate_section(section(), LEDGER), [])

    def test_new_concept_must_exist_in_ledger(self):
        errors = validate_section(section(new_concepts=[{"id": "c_nope", "name": "x", "plain": "y"}]), LEDGER)
        self.assertTrue(any("台账" in e for e in errors))

    def test_concept_introduced_before_current_step_belongs_in_recall(self):
        errors = validate_section(section(new_concepts=[{"id": "c_adamw", "name": "AdamW", "plain": "x"}]), LEDGER, current_step="step_2")
        self.assertTrue(errors)

    def test_todo_is_required(self):
        errors = validate_section(section(todo=None), LEDGER)
        self.assertTrue(any("todo" in e for e in errors))

    def test_todo_form_is_validated(self):
        errors = validate_section(section(todo={"form": "audio", "reason": "x"}), LEDGER)
        self.assertTrue(any("todo" in e for e in errors))

    def test_todo_reason_is_required(self):
        errors = validate_section(section(todo={"form": "video", "suggestion": "双曲线"}), LEDGER)
        self.assertTrue(any("reason" in e for e in errors))

    def test_manually_filled_visual_is_still_validated(self):
        bad = {"kind": "state_compare", "title": "t", "question": "q", "params": {}}
        errors = validate_section(section(visual=bad, todo=None), LEDGER)
        self.assertTrue(any("缺少参数" in e for e in errors))
        self.assertFalse(any("必须写 todo" in e for e in errors))
    def test_same_chunk_twice_in_one_step_is_rejected(self):
        sections = [section(1), section(2)]
        errors = validate_step_content(sections, LEDGER)
        self.assertTrue(any("chunk" in e for e in errors))

    def test_near_duplicate_quote_text_is_rejected(self):
        quote = {"chunk_id": "chunk_001", "line_range": [1, 2], "text": "for batch in train_loader: zero_grad"}
        sections = [section(1, quote=quote), section(2, quote={**quote, "chunk_id": "chunk_002"})]
        self.assertTrue(any("相似" in e for e in validate_step_content(sections, LEDGER)))


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd backend && python3 -m pytest tests/test_step_content.py -q`
Expected: FAIL，`ModuleNotFoundError`

- [ ] **Step 3: 实现 `step_content.py`**

```python
"""step_v4 小节结构校验：字段完整性、概念归属、跨小节去重。

本阶段 visual 恒为空、todo 必填；人工补齐 visual 后按同一套规则校验。
"""
import difflib
from itertools import combinations

from services.concepts import find_concept
from services.visual_specs import validate_todo, validate_visual

REQUIRED_KEYS = ("order", "action", "body", "new_concepts", "recall", "observable", "verify")
QUOTE_MAX_LINES = 12
QUOTE_SIMILARITY_LIMIT = 0.5


def validate_section(section: dict, ledger: dict, current_step: str | None = None) -> list[str]:
    order = section.get("order", "?")
    errors = [f"小节 {order} 缺少字段 {k}" for k in REQUIRED_KEYS if k not in section]
    if errors:
        return errors

    for concept in section.get("new_concepts") or []:
        found = find_concept(concept.get("name", ""), ledger)
        if not found or found["id"] != concept.get("id"):
            errors.append(f"小节 {order} 概念 {concept.get('name')!r} 不在台账中")
            continue
        if current_step and found["first_step"] != current_step:
            errors.append(f"小节 {order} 概念 {found['name']!r} 首次出现在 {found['first_step']}，应放进 recall")
        if not concept.get("plain"):
            errors.append(f"小节 {order} 概念 {found['name']!r} 缺少 plain 解释")

    for recall in section.get("recall") or []:
        if not (recall.get("id") or recall.get("name")):
            errors.append(f"小节 {order} recall 缺少概念引用")
        elif not recall.get("line"):
            errors.append(f"小节 {order} recall 缺少一句话提醒")

    # 人工补齐后：visual 与 todo 二选一
    visual, todo = section.get("visual"), section.get("todo")
    if visual:
        errors.extend(f"小节 {order} {e}" for e in validate_visual(visual))
        if todo:
            errors.append(f"小节 {order} 已填 visual 时应清空 todo")
    elif not todo:
        errors.append(f"小节 {order} 必须写 todo")
    else:
        errors.extend(f"小节 {order} {e}" for e in validate_todo(todo))

    visual = section.get("visual")
    if visual:
        errors.extend(f"小节 {order} {e}" for e in validate_visual(visual))
        if todo:
            errors.append(f"小节 {order} 已填 visual 时应清空 todo")

    quote = section.get("quote")
    if quote:
        text_lines = len((quote.get("text") or "").splitlines())
        if text_lines > QUOTE_MAX_LINES:
            errors.append(f"小节 {order} quote 超过 {QUOTE_MAX_LINES} 行")
        if not quote.get("chunk_id"):
            errors.append(f"小节 {order} quote 缺少 chunk_id")

    verify = section.get("verify") or {}
    if not 0 <= verify.get("answer", -1) < len(verify.get("options") or []):
        errors.append(f"小节 {order} verify.answer 越界")
    return errors


def validate_step_content(sections: list[dict], ledger: dict, current_step: str | None = None) -> list[str]:
    errors: list[str] = []
    for section in sections:
        errors.extend(validate_section(section, ledger, current_step))

    quotes = [s["quote"] for s in sections if s.get("quote")]
    chunk_ids = [q["chunk_id"] for q in quotes]
    for chunk_id in {c for c in chunk_ids if chunk_ids.count(c) > 1}:
        errors.append(f"同一 Step 内 chunk {chunk_id} 被引用多次")

    for a, b in combinations(quotes, 2):
        ratio = difflib.SequenceMatcher(None, a.get("text", ""), b.get("text", "")).ratio()
        if ratio >= QUOTE_SIMILARITY_LIMIT:
            errors.append(f"原书引用过于相似（{ratio:.2f}）：{a['chunk_id']} 与 {b['chunk_id']}")
    return errors
```

- [ ] **Step 4: 运行测试确认通过**

Run: `cd backend && python3 -m pytest tests/test_step_content.py -q`
Expected: PASS（10 passed）

- [ ] **Step 5: 提交**

```bash
git add backend/services/step_content.py backend/tests/test_step_content.py
git commit -m "feat: 小节结构校验与跨小节去重"
```

---

### Task 5: 逐小节生成 prompt

**Files:**
- Create: `backend/prompts/step_content.py`
- Test: `backend/tests/test_step_content_prompt.py`

**Interfaces:**
- Consumes: `learned_before()` 的返回结构
- Produces: `get_section_prompt(step: dict, section: dict, learned: list[dict], chunks_text: str) -> tuple[str, str]`，返回 `(system_prompt, user_message)`

- [ ] **Step 1: 写失败的测试**

```python
# backend/tests/test_step_content_prompt.py
import unittest

from prompts.step_content import get_section_prompt


class PromptTests(unittest.TestCase):
    def test_learned_concepts_are_listed_as_already_taught(self):
        system, user = get_section_prompt(
            {"step_id": "step_17", "title": "训练循环", "type": "coding", "objective": "跑通"},
            {"order": 10, "action": "实现主循环", "detail": "原书代码"},
            [{"id": "c_adamw", "name": "AdamW", "plain": "一种优化器"}],
            "[1] 5.2 训练 LLM\n内容",
        )
        self.assertIn("已经教过", system)
        self.assertIn("AdamW", user)

    def test_prompt_requires_todo_with_form(self):
        system, _ = get_section_prompt({"step_id": "s", "title": "t", "type": "coding", "objective": "o"}, {"order": 1, "action": "a"}, [], "")
        self.assertIn("form", system)
        self.assertIn("interactive", system)
        self.assertIn("reason", system)

    def test_prompt_forbids_generating_visual(self):
        system, _ = get_section_prompt({"step_id": "s", "title": "t", "type": "coding", "objective": "o"}, {"order": 1, "action": "a"}, [], "")
        self.assertIn("visual 一律填 null", system)

    def test_prompt_forbids_repeating_recall_definitions(self):
        system, _ = get_section_prompt({"step_id": "s", "title": "t", "type": "coding", "objective": "o"}, {"order": 1, "action": "a"}, [], "")
        self.assertIn("不要重复", system)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd backend && python3 -m pytest tests/test_step_content_prompt.py -q`
Expected: FAIL，`ModuleNotFoundError`

- [ ] **Step 3: 实现 prompt**

```python
"""逐小节生成 step_v4 内容的 prompt。

一次只生成一个小节，保证每个小节的 body 只讲这一步的新机制；
「已经教过什么」由概念台账提供。本阶段可视化一律留 todo。
"""


def get_section_prompt(step: dict, section: dict, learned: list[dict], chunks_text: str) -> tuple[str, str]:
    learned_list = "\n".join(f"- {c['id']}: {c['name']}" for c in learned)
    system = f"""你是一位教学编排师，为「{step.get('title', '')}」这个步骤中的一个小节写内容。

## 已经教过的概念（不要重复解释）
{learned_list or '（无）'}

这些概念如果在本小节再次出现，只在 recall 里用一句话提醒它在本次的作用，不要重新定义。recall 的 id 必须取自上面这份清单。

## 输出
只能输出一个 JSON 对象，字段如下：

- body: 本小节新增机制的解释。篇幅按内容复杂度决定，没有字数限制；凡是已经讲过的内容不要重复。
- new_concepts: 本小节首次引入的概念数组（通常 0-2 个，内容多可更多）。每项 {{"id", "name", "plain"}}；plain 必须说人话，不复述术语本身。id 一律写成 `c_` + 概念名去掉空格和常见后缀（优化器/模型/函数/机制）的小写形式，例如「梯度清零」写成 `c_梯度清零`、「AdamW 优化器」写成 `c_adamw`。
- recall: 与上文相关的已有概念数组，每项 {{"id", "name", "line"}}；line 一句话。
- visual: 本阶段**一律填 null**，不做可视化生成。
- todo: 每个小节必填，{{"form", "reason", "suggestion"}}。form 取值与含义：
  - interactive：手动点击/拖拽的交互演示
  - video：视频
  - diagram：静态图解
  - animation：自动播放的动画
  reason 写清「这里为什么需要演示」，suggestion 写清建议的做法，供人工补齐时参考。
- quote: 原书引用，{{"chunk_id", "line_range", "text"}}，text 最多 12 行，只贴与本小节直接相关的片段。
- observable: 本小节做完后应观察到什么（一句话）。
- verify: 检查题，{{"question", "options", "answer", "explanation"}}。

## todo 的写法
- 操作顺序、状态变化、矩阵形状这类能动手试的，form 选 interactive。
- 分步骤推进的机制（前向、反向、逐 token 生成），form 选 animation。
- 结构与关系（数据从哪来、几个组件怎么接），form 选 diagram。
- 涉及真实运行数据的（loss 曲线、生成文本质量、训练耗时、收敛速度），form 选 video 或 interactive，并在 reason 里说明需要真实运行数据。
- 不要在前端编造任何数值。

## 其他约束
- 不要重复 recall 中概念的定义。
- 不要重写整个工程；本小节只讲新增了什么。
- 沿用前面已引入的类、函数、接口名。"""

    user = f"""当前步骤：{step.get('title', '')}（类型 {step.get('type', '')}）
步骤目标：{step.get('objective', '')}

当前小节：第 {section.get('order')} 节 {section.get('action', '')}
小节原有说明：{section.get('detail', '')}

原书相关片段：
{chunks_text}

请输出这个小节的 JSON。"""
    return system, user
```

- [ ] **Step 4: 运行测试确认通过**

Run: `cd backend && python3 -m pytest tests/test_step_content_prompt.py -q`
Expected: PASS（4 passed）

- [ ] **Step 5: 提交**

```bash
git add backend/prompts/step_content.py backend/tests/test_step_content_prompt.py
git commit -m "feat: 逐小节生成 prompt"
```

---

### Task 6: 生成脚本与缓存写入

**Files:**
- Create: `backend/scripts/generate_step_v4.py`
- Modify: `backend/services/course_refinement.py`（新增 `save_step_v4()` / `load_step_v4()`）
- Test: `backend/tests/test_step_v4_storage.py`

**Interfaces:**
- Consumes: `get_section_prompt()`、`validate_step_content()`、`load_ledger()`、`learned_before()`、`services.llm_client.chat`
- Produces:
  - `save_step_v4(step_id: str, sections: list[dict], data_dir: Path | None = None) -> Path`
  - `load_step_v4(step_id: str, data_dir: Path | None = None) -> list[dict] | None`
  - 缓存字段：`stepDetail.step_v4 = {"content_version": 4, "sections": [...]}`，与既有 `stepDetail` 并存，不删除任何旧字段

- [ ] **Step 1: 写失败的测试**

```python
# backend/tests/test_step_v4_storage.py
import json
import tempfile
import unittest
from pathlib import Path

from services import course_refinement as service


class StepV4StorageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.data = Path(self.temp.name)
        (self.data / "cache" / "steps").mkdir(parents=True)
        self.sections = [{"order": 1, "action": "a", "body": "b", "new_concepts": [], "recall": [],
                          "visual": None, "todo": {"form": "interactive", "reason": "r", "suggestion": "s"},
                          "quote": None, "observable": "o",
                          "verify": {"question": "q", "options": ["x"], "answer": 0, "explanation": "e"}}]

    def test_save_then_load_round_trip(self):
        service.save_step_v4("step_17", self.sections, self.data)
        self.assertEqual(service.load_step_v4("step_17", self.data)["sections"], self.sections)

    def test_save_preserves_existing_user_cache(self):
        path = service.cache_directory(self.data) / "step_17.json"
        path.write_text(json.dumps({"stepDetail": {}, "aiCache": {"notes": {"0": "我的笔记"}}}))
        service.save_step_v4("step_17", self.sections, self.data)
        saved = json.loads(path.read_text())
        self.assertEqual(saved["aiCache"]["notes"], {"0": "我的笔记"})
        self.assertEqual(saved["stepDetail"]["step_v4"]["content_version"], 4)

    def test_load_returns_none_when_absent(self):
        self.assertIsNone(service.load_step_v4("step_17", self.data))


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd backend && python3 -m pytest tests/test_step_v4_storage.py -q`
Expected: FAIL，`AttributeError: module 'services.course_refinement' has no attribute 'save_step_v4'`

- [ ] **Step 3: 在 `course_refinement.py` 末尾追加**

```python
def load_step_v4(step_id, data_dir=DATA_DIR):
    """Return the generated step_v4 payload for a lesson, or None."""
    path = cache_directory(data_dir) / f'{step_id}.json'
    if not path.exists():
        return None
    detail = json.loads(path.read_text()).get('stepDetail') or {}
    return detail.get('step_v4')


def save_step_v4(step_id, sections, data_dir=DATA_DIR):
    """Write step_v4 next to existing detail without touching learner data."""
    path = cache_directory(data_dir) / f'{step_id}.json'
    path.parent.mkdir(parents=True, exist_ok=True)
    existing = json.loads(path.read_text()) if path.exists() else {}
    detail = existing.get('stepDetail') or {}
    detail['step_v4'] = {'content_version': 4, 'sections': sections}
    _write_json(path, {'stepDetail': detail, 'aiCache': existing.get('aiCache') or {}})
    return path
```

`_write_json` 已从 `services.curriculum` 导入（见文件顶部 import），无需额外引入。

- [ ] **Step 4: 运行测试确认通过**

Run: `cd backend && python3 -m pytest tests/test_step_v4_storage.py -q`
Expected: PASS（3 passed）

- [ ] **Step 5: 写生成脚本**

```python
# backend/scripts/generate_step_v4.py
"""为指定步骤逐小节生成 step_v4 内容。

Usage:
    python scripts/generate_step_v4.py step_17 [--dry-run]

--dry-run 只打印校验结果，不调用 LLM、不写缓存，用于检查 prompt 装配。
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from prompts.step_content import get_section_prompt  # noqa: E402
from services.concepts import learned_before, load_ledger  # noqa: E402
from services.course_refinement import load_original, save_step_v4  # noqa: E402
from services.llm_client import chat  # noqa: E402
from services.step_content import validate_step_content  # noqa: E402

BOOK_ID = "build-a-large-language-model-cn"
DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


def chunks_for(step: dict, book: dict) -> str:
    wanted = " ".join(step.get("chapter_refs", []))
    parts = [f"[{c['id']}] {c['heading']}\n{c.get('content', '')[:1200]}"
             for c in book["chunks"] if c.get("heading", "") in wanted or any(w in c.get("heading", "") for w in wanted.split(" - "))]
    return "\n\n".join(parts) or "\n\n".join(f"[{c['id']}] {c['heading']}" for c in book["chunks"][:3])


def main() -> int:
    step_id = sys.argv[1] if len(sys.argv) > 1 else "step_17"
    dry_run = "--dry-run" in sys.argv
    original = load_original(DATA)
    book = json.load(open(os.path.join(DATA, "books", f"{BOOK_ID}.json"), encoding="utf-8"))
    ledger = load_ledger(BOOK_ID, DATA)
    step = next(s for s in original["steps"] if s["step_id"] == step_id)
    learned = learned_before(step_id, ledger)
    sections = []
    for section in original["lessons"][step_id]["action_steps"]:
        system, user = get_section_prompt(step, section, learned, chunks_for(step, book))
        if dry_run:
            print(f"--- 小节 {section['order']} prompt {len(system) + len(user)} chars")
            continue
        payload = json.loads(chat([{"role": "user", "content": user}], system_prompt=system))
        payload.update(order=section["order"], action=section["action"])
        sections.append(payload)
        print(f"小节 {section['order']} ok")
    if dry_run:
        return 0
    errors = validate_step_content(sections, ledger, current_step=step_id)
    if errors:
        print("校验失败，未写入缓存：")
        print("\n".join(" - " + e for e in errors))
        return 1
    save_step_v4(step_id, sections, DATA)
    print(f"已写入 {step_id}，{len(sections)} 个小节")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 6: 用 dry-run 验证 prompt 能装配**

Run: `cd backend && python3 scripts/generate_step_v4.py step_17 --dry-run`
Expected: 打印 14 行「小节 N prompt ... chars」，无异常

- [ ] **Step 7: 提交**

```bash
git add backend/scripts/generate_step_v4.py backend/services/course_refinement.py backend/tests/test_step_v4_storage.py
git commit -m "feat: step_v4 生成脚本与缓存写入"
```

---

### Task 7: 前端按 kind 渲染可视化

**Files:**
- Create: `frontend/src/components/StepVisual.jsx`
- Create: `frontend/src/components/TodoCard.jsx`
- Test: 手工验证（前端无测试框架），验收步骤见 Step 5

**Interfaces:**
- Consumes: `visual = {kind, title, question, params} | null`、`todo = {form, reason, suggestion}`
- Produces:
  - `<StepVisual visual={visual} todo={todo} />`：`visual` 为空时渲染 `TodoCard`；`visual` 非空但 kind 不可映射或 `params` 缺失时，渲染 `TodoCard` 并说明降级原因；否则渲染演示
  - `<TodoCard form={string} reason={string} suggestion={string} />`，`form` 显示为中文标签

- [ ] **Step 1: 建 kind 映射表**

```jsx
// frontend/src/components/StepVisual.jsx
import LearningVisual from "./LearningVisual";
import TodoCard from "./TodoCard";

// 只在 Task 7 阶段做一次过渡映射；Task 8 之后 LearningVisual 自己按 kind 查表。
const KIND_TO_TYPE = {
  shape_transform: "tensor",
  data_flow: "pipeline",
  state_compare: "training",
  param_sweep: "optimization",
  sequence_step: "attention",
  curve: "evaluation",
  metrics: "classification",
  tokens: "tokens",
};

const REQUIRED_PARAMS = {
  shape_transform: ["shapes"],
  data_flow: ["stages"],
  state_compare: ["steps"],
  param_sweep: ["param", "range"],
  sequence_step: ["sequence"],
  curve: ["series"],
  metrics: ["labels"],
  tokens: ["text"],
};

function missingParams(kind, params) {
  return (REQUIRED_PARAMS[kind] || []).filter((key) => !(params || {})[key]);
}

export default function StepVisual({ visual, todo }) {
  if (!visual) {
    return <TodoCard form={todo?.form} reason={todo?.reason} suggestion={todo?.suggestion} />;
  }
  const type = KIND_TO_TYPE[visual.kind];
  const missing = missingParams(visual.kind, visual.params);
  if (!type || missing.length) {
    return (
      <TodoCard
        form={todo?.form}
        reason={`可视化未生成：${!type ? `未知的演示类型 ${visual.kind}` : `缺少参数 ${missing.join("、")}`}`}
        suggestion={todo?.suggestion || visual.title}
      />
    );
  }
  return <LearningVisual visualization={{ type, title: visual.title, params: visual.params }} />;
}
```

- [ ] **Step 2: 建 TODO 卡片**

```jsx
// frontend/src/components/TodoCard.jsx
const FORM_LABELS = {
  interactive: "交互操作",
  video: "视频",
  diagram: "图解",
  animation: "动画",
};

export default function TodoCard({ form, reason, suggestion }) {
  return (
    <section className="todo-card" aria-label="待补充的可视化">
      <strong>TODO：这里需要加一个可视化内容</strong>
      <p className="todo-card__form">形态：{FORM_LABELS[form] || form || "待定"}</p>
      <p>{reason || "暂未确定合适的演示方式。"}</p>
      {suggestion && <p className="todo-card__suggestion">建议：{suggestion}</p>}
    </section>
  );
}
```

- [ ] **Step 3: 加样式**

在 `frontend/src/components/ActionRefinement.css` 末尾追加：

```css
.todo-card {
  border: 1px dashed var(--td-border, #d9d9d9);
  border-radius: 8px;
  padding: 12px 14px;
  margin: 12px 0;
  background: var(--td-surface-muted, #fafafa);
  font-size: 13px;
  line-height: 1.7;
}
.todo-card strong { color: var(--td-text-secondary, #666); }
.todo-card p { margin: 6px 0 0; }
.todo-card__form { color: var(--td-primary, #1677ff); font-weight: 500; }
.todo-card__suggestion { color: var(--td-text-muted, #999); }
```

- [ ] **Step 4: 让 `LearningVisual` 接受 params**

在 `LearningVisual.jsx` 的默认导出里，把 `params` 透传给视图组件（现有组件已接受 `title`，新增 `params` 不破坏它们）：

```jsx
export default function LearningVisual({ visualization }) {
  const View = chooseViewKey(visualization) === 'optimizerReference' ? OptimizerReference : VIEWS[chooseViewKey(visualization)];
  if (!View) return null;
  return <section className="learning-visual" aria-label={visualization.title}>
    <h3>{visualization.title}</h3><p className="action-refinement__muted">可交互的教学示例 · 数值在本页计算</p><View title={visualization.title} params={visualization.params} />
  </section>;
}
```

（只改 `<View .../>` 这一行，其余不动；`chooseViewKey` 在 Task 8 删除。两个 Task 都改这一行是有意的：Task 7 让旧路径先能跑，Task 8 再把 `kind` 映射接上。）

- [ ] **Step 4: 确认 step_v4 能到前端**

`getStepDetail` 的 v3 分支直接返回 `refined_lesson(step_id)`，而 `refined_lesson()` 已经通过 `saved_path` 把缓存里的 `learning_radar` 合并进返回值。给 `refined_lesson()` 追加同样的一行合并（放在 `learning_radar` 合并之后）：

```python
        if 'step_v4' in saved:
            lesson['step_v4'] = saved['step_v4']
```

- [ ] **Step 5: 手工验证三种分支**

在浏览器里打开任一步骤页，临时把 `ActionContent` 里渲染的 `visual` / `todo` 造出来验证：
1. `visual: null` + `todo: {form: "interactive", reason, suggestion}` → 出现 TODO 卡，能看到「形态：交互操作」、原因与建议。
2. `visual.kind` 改成 `"unknown"` 且给了 `todo` → 出现 TODO 卡，文案含「未知的演示类型」。
3. 合法 `visual` 且 `todo: null` → 出现交互演示（人工补齐后的路径）。

- [ ] **Step 6: 提交**

```bash
git add frontend/src/components/StepVisual.jsx frontend/src/components/TodoCard.jsx frontend/src/components/LearningVisual.jsx frontend/src/components/ActionRefinement.css backend/services/course_refinement.py
git commit -m "feat: 按 kind 渲染可视化，缺演示时展示 TODO 卡"
```

---

### Task 8: 原书定位组件替换整段引用

**Files:**
- Create: `frontend/src/components/BookLocator.jsx`
- Modify: `frontend/src/components/ActionContent.jsx`
- Modify: `frontend/src/components/LearningVisual.jsx`（删除 `chooseViewKey` 的标题正则）
- Test: 手工验证

**Interfaces:**
- Consumes: `quote = {chunk_id, line_range, text}`、`getCurriculumSource(bookId, chunkId)` 返回 `{title, url, content}`
- Produces: `<BookLocator bookId={string} quote={object} />`，渲染标题、行号、≤12 行代码块和原书链接；不再拉取整段原文

- [ ] **Step 1: 建 `BookLocator`**

```jsx
// frontend/src/components/BookLocator.jsx
import { useState } from "react";
import { BookOutlined } from "@ant-design/icons";
import { getCurriculumSource } from "../api/client";

export default function BookLocator({ bookId, quote }) {
  const [url, setUrl] = useState("");
  if (!quote?.chunk_id) return null;
  const range = quote.line_range ? `第 ${quote.line_range[0]}–${quote.line_range[1]} 行` : "";
  const loadUrl = () => {
    if (url) return;
    getCurriculumSource(bookId, quote.chunk_id).then((source) => setUrl(source.url), () => {});
  };
  return (
    <section className="book-locator">
      <div className="book-locator__head">
        <BookOutlined /> 原书出处 {range}
        <button type="button" className="book-locator__link" onClick={loadUrl}>
          {url ? <a href={url} target="_blank" rel="noreferrer">在原书中查看</a> : "在原书中查看"}
        </button>
      </div>
      {quote.text && <pre className="book-locator__code"><code>{quote.text}</code></pre>}
    </section>
  );
}
```

`loadUrl` 拿到 `url` 后由下面的 `useEffect` 替换按钮内容——为保持组件简单，改为在 `onClick` 里直接 `window.open(url)`：

```jsx
  const openSource = async () => {
    const target = url || (await getCurriculumSource(bookId, quote.chunk_id)).url;
    if (!url) setUrl(target);
    window.open(target, "_blank", "noreferrer");
  };
```

最终组件用 `openSource` 作为按钮的 `onClick`，按钮文案固定为「在原书中查看」。

- [ ] **Step 2: 重写 `ActionContent` 的渲染主体**

把 `ActionContent.jsx` 中 `refinement &&` 分支里的内容整段替换为下面的结构；同时删除文件顶部的 `SourceExcerpt` 函数与对 `getCurriculumSource` 的导入：

```jsx
    {refinement && <div className="action-refinement">
      {refinement.recall?.length > 0 && <div className="action-refinement__recall">
        {refinement.recall.map((item) => <p key={item.id}>{item.line}</p>)}
      </div>}
      {refinement.body && <div className="ap-step-card__detail"><MarkdownContent content={refinement.body} /></div>}
      <StepVisual visual={refinement.visual} todo={refinement.todo} />
      {refinement.quote && <BookLocator bookId={bookId} quote={refinement.quote} />}
      {refinement.new_concepts?.length > 0 && <div className="action-refinement__concepts">
        {refinement.new_concepts.map((concept) => <section key={concept.id}>
          <strong>{concept.name}</strong>
          <p>{concept.plain}</p>
        </section>)}
      </div>}
      {refinement.observable && <div className="action-refinement__expected"><strong>观察什么</strong><MarkdownContent content={refinement.observable} /></div>}
      {check && <div className="action-refinement__check">
        <strong id={`${id}-check`}>{check.question}</strong>
        <Radio.Group aria-labelledby={`${id}-check`} value={answer} onChange={(event) => onLearningUpdate({ actionIndex: index, answers: { [key]: event.target.value } })}>
          {check.options.map((option, optionIndex) => <Radio key={optionIndex} value={optionIndex}>{option}</Radio>)}
        </Radio.Group>
        <div aria-live="polite" className="action-refinement__expected">
          <strong>答案：{check.options[check.answer]}</strong>
          <MarkdownContent content={check.explanation} />
        </div>
      </div>}
      <div className="action-refinement__note">
        <label htmlFor={`${id}-note`}>本小节的观察与疑问</label>
        <Input.TextArea id={`${id}-note`} value={learning.notes?.[key] || ""} onChange={(event) => onLearningUpdate({ actionIndex: index, notes: { [key]: event.target.value } })} autoSize={{ minRows: 2, maxRows: 8 }} placeholder="记下实际观察、自己的解释或还没弄懂的地方" />
      </div>
    </div>}
```

改动要点：检查题的答案与解析**常驻显示**（原来的「判断一致 / 再对照一下」按作答状态切换的那段删除）；不再渲染 `detail` 大段代码、`workbench`、`explanation` 之外的折叠区。

对旧数据（没有 `body` 的 v3 小节），加一个兼容分支，放在 `refinement` 渲染之前：

```jsx
    {refinement && !refinement.body && refinement.concise && (
      <div className="ap-step-card__detail"><MarkdownContent content={refinement.concise} /></div>
    )}
```

- [ ] **Step 3: 删除 `LearningVisual` 的标题正则选组件**

删除 `chooseViewKey()` 函数，默认导出改为：

```jsx
const KIND_TO_VIEW = {
  shape_transform: "tensor",
  data_flow: "pipeline",
  state_compare: "training",
  param_sweep: "optimization",
  sequence_step: "attention",
  curve: "evaluation",
  metrics: "classification",
  tokens: "tokens",
};

export default function LearningVisual({ visualization }) {
  const key = KIND_TO_VIEW[visualization?.kind] || visualization?.type;
  const View = VIEWS[key];
  if (!View) return null;
  return <section className="learning-visual" aria-label={visualization.title}>
    <h3>{visualization.title}</h3><p className="action-refinement__muted">可交互的教学示例 · 数值在本页计算</p><View title={visualization.title} params={visualization.params} />
  </section>;
}
```

同时把 `StepVisual.jsx` 里的 `KIND_TO_TYPE` / `REQUIRED_PARAMS` 收成一份：`StepVisual` 只做校验与 TODO 降级，校验通过后把 `visual.kind` 原样传给 `LearningVisual`（`LearningVisual` 自己完成 kind→组件的映射），并把旧的 `visualization={type, ...}` 写法改为 `visualization={{ ...visual }}`。

- [ ] **Step 4: 手工验证**

1. 打开 step_17，任一小节：原书区只显示 ≤12 行引用与「在原书中查看」按钮，点击打开原书页面。
2. 检查题：答案与解析在未作答时就显示。
3. 页面内不再出现「本节操作与完整代码」大段区域。

- [ ] **Step 5: 提交**

```bash
git add frontend/src/components/BookLocator.jsx frontend/src/components/ActionContent.jsx frontend/src/components/LearningVisual.jsx frontend/src/components/StepVisual.jsx
git commit -m "feat: 原书精确定位替换整段引用，检查题常驻答案"
```

---

### Task 9: 动线收口——删除折叠与关联阅读

**Files:**
- Modify: `frontend/src/components/StepActionPanel.jsx:59-146`（删除 `KnowledgeMapSection`）
- Modify: `frontend/src/components/StepActionPanel.jsx` 中 `RelatedReading` 的调用点
- Modify: `frontend/src/components/ActionContent.jsx`（确认无折叠控件残留）
- Test: `backend`/`frontend` 的 grep 校验 + 手工走查

**Interfaces:**
- Consumes: 无
- Produces: 步骤页组件中不再出现 `KnowledgeMapSection`、`RelatedReading`、`depth-toggle`、`expandedId`

- [ ] **Step 1: 找到调用点**

Run: `grep -n "KnowledgeMapSection\|RelatedReading\|depth-toggle\|按依赖顺序排列" frontend/src/components/StepActionPanel.jsx frontend/src/pages/LearningPage.jsx`
Expected: 输出 `KnowledgeMapSection` 定义与调用、`RelatedReading` 调用；记录行号

- [ ] **Step 2: 删除 `KnowledgeMapSection`**

删除 `StepActionPanel.jsx` 中 `function KnowledgeMapSection(...)` 整个函数，以及它被调用的 JSX 行。用不到的导入（`NodeIndexOutlined`、`CaretRightOutlined` 若仅此处使用）一并删除。

- [ ] **Step 3: 删除 `RelatedReading`**

删除 `StepActionPanel.jsx` / `LearningPage.jsx` 中对 `<RelatedReading relatedReading={...} />` 的调用与对应 import。`frontend/src/components/RelatedReading.jsx` 文件本身保留（`/knowledge-map` 复盘页可能复用），只是不再出现在步骤动线里。

- [ ] **Step 4: grep 校验**

Run: `grep -rn "KnowledgeMapSection\|depth-toggle\|按依赖顺序排列\|RelatedReading" frontend/src/components/StepActionPanel.jsx frontend/src/components/ActionContent.jsx`
Expected: 无输出

Run: `cd frontend && npm run build`
Expected: 构建成功，无未使用导入报错

- [ ] **Step 5: 手工走查三件事**

1. Step 17 逐个小节：同一段原书文字不再出现两次（对照 `concepts.json` 与各小节 `quote.chunk_id`）。
2. 页面中无折叠控件：`Collapse`、`expanded`、`显示答案` 在 `ActionContent.jsx` 中无命中。
3. 右侧学习雷达与改动前一致。

- [ ] **Step 6: 提交**

```bash
git add frontend/src/components/StepActionPanel.jsx frontend/src/components/ActionContent.jsx
git commit -m "refactor: 步骤动线移除知识图谱折叠与关联阅读"
```

---

### Task 10: 生成 step_17 并验证去重效果

**Files:**
- Modify: `backend/data/cache/steps/build-a-large-language-model-cn__从零构建一个大语言模型-d0f7b127/step_17.json`（脚本产物）
- Test: `backend/tests/test_step17_dedup.py`

**Interfaces:**
- Consumes: `load_step_v4("step_17")`、`validate_step_content()`
- Produces: 一个回归测试，把「Step 17 内不存在重复原书引用」固定下来

- [ ] **Step 1: 写失败的测试（先确认机制有效）**

```python
# backend/tests/test_step17_dedup.py
import unittest

from services.concepts import load_ledger
from services.course_refinement import DATA_DIR, load_step_v4
from services.step_content import validate_step_content


class Step17DedupTests(unittest.TestCase):
    def test_step_17_has_no_duplicate_book_quotes(self):
        payload = load_step_v4("step_17", DATA_DIR)
        self.assertIsNotNone(payload, "先运行 python scripts/generate_step_v4.py step_17")
        ledger = load_ledger("build-a-large-language-model-cn", DATA_DIR)
        self.assertEqual(validate_step_content(payload["sections"], ledger, current_step="step_17"), [])

    def test_every_section_has_a_todo_with_form(self):
        payload = load_step_v4("step_17", DATA_DIR)
        for section in payload["sections"]:
            self.assertIsNone(section.get("visual"), section["order"])
            self.assertIn(section["todo"]["form"], {"interactive", "video", "diagram", "animation"})


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd backend && python3 -m pytest tests/test_step17_dedup.py -q`
Expected: FAIL，`AssertionError: 先运行 python scripts/generate_step_v4.py step_17`

- [ ] **Step 3: 生成 step_17**

Run: `cd backend && python3 scripts/generate_step_v4.py step_17`
Expected: 打印 14 行「小节 N ok」与「已写入 step_17，14 个小节」；若打印「校验失败」，按提示逐个修正 prompt 后重跑，不要绕过校验

- [ ] **Step 4: 运行测试确认通过**

Run: `cd backend && python3 -m pytest tests/test_step17_dedup.py -q`
Expected: PASS（2 passed）

- [ ] **Step 5: 统计 TODO 形态分布**

Run: `cd backend && python3 -c "import json,collections;p=json.load(open('data/cache/steps/build-a-large-language-model-cn__从零构建一个大语言模型-d0f7b127/step_17.json'));s=p['stepDetail']['step_v4']['sections'];print(collections.Counter(x['todo']['form'] for x in s));print('visual',sum(1 for x in s if x.get('visual')))"`
Expected: 14 个小节全部有 todo，`visual` 为 0；形态分布供后续补齐时排优先级

- [ ] **Step 6: 提交**

```bash
git add backend/data/cache/steps backend/tests/test_step17_dedup.py
git commit -m "feat: 生成 step_17 线性小节内容并固化去重回归测试"
```

---

## 自检

**Spec 覆盖**

| Spec 要求 | 对应任务 |
|---|---|
| 概念台账 `concepts.json` | Task 2 |
| 小节扁平结构（`body`/`new_concepts`/`recall`/`visual`/`quote`/`observable`/`verify`/`todo`） | Task 4、Task 5 |
| 篇幅不限，只约束不重复 | Task 4（只校验概念归属与去重，无长度校验）、Task 5（prompt 明确） |
| `quote` ≤12 行、每个 Step 内 chunk 唯一 | Task 4 |
| 可视化一律留 TODO（`form` 四种形态） | Task 3（`TODO_FORMS`）、Task 4（校验）、Task 5（prompt 规定 visual 恒为 null） |
| `visual` 字段保留，人工补齐时按 kind 与 params 校验 | Task 3、Task 4、Task 7 |
| 前端按 kind 查表，废弃标题正则 | Task 7、Task 8 |
| 未填 `visual` 时渲染 TODO 卡（含形态、原因、建议） | Task 7 |
| 原书定位 + 短引用替代整段 | Task 1、Task 8 |
| 前置知识内联，删除 `knowledge_map` 列表与 `related_reading` | Task 9 |
| 检查题答案常驻显示 | Task 8 |
| 学习雷达不动 | 全局约束；Task 9 的 grep 校验只涉及 `StepActionPanel` / `ActionContent` |
| 迁移不覆盖用户数据 | Task 6 |
| 原书行号回填 | Task 1 |

**已知偏差**

- Spec 提到「`detail_override` 保留字段名但不再渲染大段内容」：Task 8 的重写已删掉 `detail` 大段渲染，但 `detail_override` 字段本身仍在数据层保留，符合 spec。
- Spec 提到「Step 级 `knowledge_map` 不再渲染」：Task 9 删除 `KnowledgeMapSection` 即达成；`stepDetail.knowledge_map` 数据保留给生成链路。
