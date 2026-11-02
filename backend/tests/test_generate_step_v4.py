import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from services.course_refinement import cache_directory

ROOT = Path(__file__).resolve().parents[1]


def _load_script():
    spec = importlib.util.spec_from_file_location(
        "generate_step_v4", ROOT / "scripts" / "generate_step_v4.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _payload(**overrides):
    payload = {"order": 0, "action": "", "body": "正文", "new_concepts": [], "recall": [],
               "visual": None, "todo": {"form": "interactive", "reason": "要看", "suggestion": "点一点"},
               "quote": None, "observable": "观察", "verify": {"question": "q", "options": ["a", "b"],
                                                              "answer": 0, "explanation": "e"}}
    payload.update(overrides)
    return payload


class GenerateStepV4Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.data = Path(self.temp.name)
        for part in ("curriculum", "books"):
            (self.data / part).mkdir(parents=True)
        original = {
            "book_id": "build-a-large-language-model-cn",
            "goal": "g", "title": "t",
            "steps": [
                {"step_id": "step_1", "title": "第一步", "type": "concept", "objective": "o1",
                 "key_concepts": [], "chapter_refs": ["1.第一章.md - 1.1 节"]},
                {"step_id": "step_2", "title": "第二步", "type": "coding", "objective": "o2",
                 "key_concepts": ["A"], "chapter_refs": ["1.第一章.md - 1.2 节"]},
            ],
            "lessons": {"step_2": {"action_steps": [
                {"order": 1, "action": "甲", "detail": "d1"},
                {"order": 2, "action": "乙", "detail": "d2"},
            ]}},
        }
        book = {"book_id": "build-a-large-language-model-cn", "title": "书", "chunks": [
            {"id": "chunk_001", "heading": "1.第一章.md", "level": 1, "content": ""},
            {"id": "chunk_002", "heading": "1.2 节", "content": "原文一"},
            {"id": "chunk_003", "heading": "1.3 节", "content": "原文二"},
            # 同章的 Listing 与空正文块：候选池要带上前者、丢掉后者。
            {"id": "chunk_004", "heading": "Listing 1.2", "content": "for step in range(n):"},
            {"id": "chunk_005", "heading": "1.4 空节", "content": ""},
        ]}
        ledger = {"book_id": "build-a-large-language-model-cn",
                  "step_order": ["step_1", "step_2"],
                  "concepts": [{"id": "c_a", "name": "A", "first_step": "step_1"}]}
        self._write("curriculum/llm-course-original.json", original)
        self._write("books/build-a-large-language-model-cn.json", book)
        self._write("curriculum/concepts.json", ledger)
        self.ledger = ledger
        self.script = _load_script()

    def _write(self, name, value):
        path = self.data / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")

    def _run(self, *argv, chat=None):
        out = io.StringIO()
        kwargs = {"data_dir": self.data}
        with contextlib.redirect_stdout(out):
            if chat is None:
                with mock.patch.object(self.script, "chat",
                                       side_effect=AssertionError("不应调用 LLM")):
                    code = self.script.main(list(argv), **kwargs)
            else:
                with mock.patch.object(self.script, "chat", chat):
                    code = self.script.main(list(argv), **kwargs)
        return code, out.getvalue()

    def test_dry_run_prints_prompts_without_llm_or_cache(self):
        code, out = self._run("step_2", "--dry-run")
        self.assertEqual(code, 0)
        self.assertIn("小节 1 prompt", out)
        self.assertIn("小节 2 prompt", out)
        self.assertFalse(cache_directory(self.data).exists())

    def test_dry_run_leaves_existing_cache_untouched(self):
        path = cache_directory(self.data) / "step_2.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"stepDetail": {}, "aiCache": {"notes": {"0": "旧"}}}),
                        encoding="utf-8")
        before = path.read_bytes()
        code, _ = self._run("step_2", "--dry-run")
        self.assertEqual(code, 0)
        self.assertEqual(path.read_bytes(), before)

    def test_missing_step_reports_without_touching_cache(self):
        code, out = self._run("step_9", "--dry-run")
        self.assertEqual(code, 2)
        self.assertIn("step_9", out)

    def test_candidate_pool_includes_listings_but_not_empty_chunks(self):
        code, out = self._run("step_2", "--dry-run")
        self.assertEqual(code, 0)
        # 1.2 节 + 1.3 节 + Listing 1.2；1.4 空节与空正文的章头都不进池。
        self.assertIn("来自 3 个 chunk", out)
        text = self.script.chunks_text(
            {"chapter_refs": ["1.第一章.md - 1.2 节"]},
            json.loads((self.data / "books/build-a-large-language-model-cn.json").read_text()))
        self.assertIn("原文一", text)
        self.assertIn("for step in range(n):", text)

    def test_visual_must_be_null(self):
        visual = {"kind": "tokens", "title": "分词", "params": {"text": "hello wall"}}
        payloads = iter([_payload(visual=visual, todo=None), _payload()])
        code, out = self._run("step_2", chat=lambda *a, **k: json.dumps(next(payloads)))
        self.assertEqual(code, 1)
        self.assertIn("小节 1 visual 必须为 null", out)
        self.assertIn("涉及小节：1", out)
        # 合法 visual + 空 todo 能通过 validate_step_content，所以脚本必须自己拒。
        self.assertEqual(self.script.validate_step_content(
            [{**_payload(visual=visual, todo=None), "order": 1, "action": "甲"}], self.ledger), [])
        self.assertFalse(cache_directory(self.data).exists())

    def test_duplicate_chunk_reports_sections_and_skips_cache(self):
        payloads = iter([
            _payload(quote={"chunk_id": "chunk_002", "line_range": [1, 2], "text": "原文一"}),
            _payload(quote={"chunk_id": "chunk_002", "line_range": [3, 4], "text": "完全不同的内容"}),
        ])
        code, out = self._run("step_2", chat=lambda *a, **k: json.dumps(next(payloads)))
        self.assertEqual(code, 1)
        self.assertIn("未写入缓存", out)
        self.assertIn("小节 1 与 小节 2", out)
        self.assertIn("涉及小节：1, 2", out)
        self.assertFalse(cache_directory(self.data).exists())

    def test_success_keeps_quote_and_null_visual(self):
        quote = {"chunk_id": "chunk_002", "line_range": [1, 2], "text": "原文一"}
        payloads = iter([
            _payload(quote=quote),
            # visual 恒为 null、todo 必填；quote 原样保留，不能被合并步骤弄丢。
            _payload(quote={"chunk_id": "chunk_003", "line_range": [5, 6],
                            "text": "for epoch in range(num_epochs):"},
                     visual=None),
        ])
        code, out = self._run("step_2", chat=lambda *a, **k: json.dumps(next(payloads)))
        self.assertEqual(code, 0)
        saved = json.loads((cache_directory(self.data) / "step_2.json").read_text())
        sections = saved["stepDetail"]["step_v4"]["sections"]
        self.assertEqual([s["order"] for s in sections], [1, 2])
        self.assertEqual([s["action"] for s in sections], ["甲", "乙"])
        self.assertEqual(sections[0]["quote"], quote)
        self.assertIsNone(sections[0]["visual"])


if __name__ == "__main__":
    unittest.main()
