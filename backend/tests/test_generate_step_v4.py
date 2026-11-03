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
    payload = {"order": 0, "action": "", "body": "正文\n\n## 一个具体例子\n\n示例数值。", "new_concepts": [], "recall": [],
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
            # 章首目录块：「1.第一章」是章标题本身，chapter_path 为空 —— 只列本章涵盖什么，
            # 没有可引用的解释性内容，不能进候选片段，否则模型会拿目录冒充原文。
            {"id": "chunk_006", "heading": "1.第一章", "level": 1, "chapter_path": [],
             "content": "本章涵盖以下内容：\n\n- 甲\n- 乙\n\n- [1.1 节](#11-节)"},
            {"id": "chunk_002", "heading": "1.2 节", "content": "原文一"},
            {"id": "chunk_003", "heading": "1.3 节", "content": "原文二"},
            # 同章的 Listing 与空正文块：候选池要带上前者、丢掉后者。
            {"id": "chunk_004", "heading": "Listing 1.2", "content": "for step in range(n):"},
            {"id": "chunk_005", "heading": "1.4 空节", "content": ""},
        ]}
        ledger = {"book_id": "build-a-large-language-model-cn",
                  "step_order": ["step_1", "step_2"],
                  "concepts": [{"id": "c_a", "name": "A", "first_step": "step_1"},
                               {"id": "c_b", "name": "B", "first_step": "step_2"}]}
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
        # 1.2 节 + 1.3 节 + Listing 1.2；1.4 空节、空正文的章头与章首目录都不进池。
        self.assertIn("来自 3 个 chunk", out)
        text = self.script.chunks_text(
            {"chapter_refs": ["1.第一章.md - 1.2 节"]},
            json.loads((self.data / "books/build-a-large-language-model-cn.json").read_text()))
        self.assertIn("原文一", text)
        self.assertIn("for step in range(n):", text)

    def test_chapter_opening_chunk_is_not_offered_as_quote_source(self):
        # 章首目录块既不在摘录文本里，也不在候选池里：模型看不到就选不到。
        step = {"chapter_refs": ["1.第一章.md - 1.2 节"]}
        book = json.loads((self.data / "books/build-a-large-language-model-cn.json").read_text())
        text = self.script.chunks_text(step, book)
        self.assertNotIn("本章涵盖以下内容", text)
        self.assertNotIn("[chunk_006]", text)
        self.assertNotIn("chunk_006", [chunk["id"] for chunk in self.script.chunks_for(step, book)])
        # 章正文（非目录）的 Listing 仍然可引，别把过滤做过火。
        self.assertIn("[chunk_004]", text)

    def test_real_chapter_opening_chunk_is_filtered(self):
        # 夹具书里的 chunk_069 是第 5 章章首目录（level 1、chapter_path 为空），
        # 它就是真实 run 里被小节 11 当头引用、导致引文低价值的那一块。
        path = ROOT / "data" / "books" / "build-a-large-language-model-cn.json"
        if not path.exists():
            self.skipTest("全书数据不在本 worktree")
        book = json.loads(path.read_text(encoding="utf-8"))
        step = {"chapter_refs": ["5.在无标记数据集上进行预训练.md - 5.2 训练 LLM"]}
        text = self.script.chunks_text(step, book)
        self.assertNotIn("chunk_069", text)
        self.assertNotIn("本章涵盖以下内容", text)
        # 同章的正文与 Listing 必须留着，否则小节就无原文可引。
        self.assertIn("[chunk_079]", text)
        self.assertIn("def train_model_simple", text)

    def test_title_alone_does_not_disqualify_a_chunk(self):
        # 只按「标题 == 章名」判定就会误伤：本书 104 个 level-1 块全部 chapter_path 为空，
        # 96 个是正文/Listing。附录 E 的章首是正常段落，标题同样等于章名。
        prose = {"id": "chunk_appendix", "heading": "附录X. 微调简介", "level": 1, "chapter_path": [],
                 "content": "本附录介绍低秩适应 (LoRA)，这是最广泛使用的参数高效微调技术之一。"}
        toc = {"id": "chunk_toc", "heading": "附录X. 微调简介", "level": 1, "chapter_path": [],
               "content": "- [X.1 预热](#x1-预热)\n- [X.2 衰减](#x2-衰减)\n\n-----\n\n正文从这里开始"}
        self.assertFalse(self.script._is_chapter_opening(prose, "附录X.微调简介"))
        # 锚点链接开头同样只是导览。
        self.assertTrue(self.script._is_chapter_opening(toc, "附录X.微调简介"))
        # 不是 level 1、或标题对不上章名，一律不算导览。
        self.assertFalse(self.script._is_chapter_opening({**toc, "level": 2}, "附录X.微调简介"))
        self.assertFalse(self.script._is_chapter_opening(toc, "别的章"))

    def test_real_book_keeps_appendix_prose_and_drops_all_openings(self):
        path = ROOT / "data" / "books" / "build-a-large-language-model-cn.json"
        if not path.exists():
            self.skipTest("全书数据不在本 worktree")
        book = json.loads(path.read_text(encoding="utf-8"))
        owners = self.script._chapter_of(book)
        dropped = {chunk["id"] for chunk in book["chunks"]
                   if self.script._is_chapter_opening(chunk, owners.get(chunk["id"], ""))}
        # 实测：7 章 + 4 个附录的导览块，共 11 个，全部是「本章涵盖」或锚点目录。
        self.assertEqual(len(dropped), 11)
        # 附录 E 的章首是正文，不能被误删。
        self.assertIn("chunk_240", {chunk["id"] for chunk in book["chunks"]})
        self.assertNotIn("chunk_240", dropped)

    def test_visual_must_be_null(self):
        visual = {"kind": "tokens", "title": "分词", "params": {"text": "hello wall"}}
        # 小节 1 一直返回非法 visual：重试到上限后失败，不能再往下生成小节 2。
        code, out = self._run("step_2",
                              chat=lambda *a, **k: json.dumps(_payload(visual=visual, todo=None)))
        self.assertEqual(code, 1)
        self.assertIn("小节 1 visual 必须为 null", out)
        self.assertIn("涉及小节：1", out)
        # 合法 visual + 空 todo 能通过 validate_step_content，所以脚本必须自己拒。
        self.assertEqual(self.script.validate_step_content(
            [{**_payload(visual=visual, todo=None), "order": 1, "action": "甲"}], self.ledger), [])
        self.assertFalse(cache_directory(self.data).exists())

    def test_duplicate_chunk_reports_sections_and_skips_cache(self):
        # 小节 2 被剔掉 chunk_002 之后仍硬引用它：即时校验报重复，重试耗尽后不写缓存。
        quote = {"chunk_id": "chunk_002", "line_range": [1, 2], "text": "原文一"}
        code, out = self._run("step_2", chat=lambda *a, **k: json.dumps(_payload(quote=quote)))
        self.assertEqual(code, 1)
        self.assertIn("未写入缓存", out)
        self.assertIn("小节 1 与 小节 2", out)
        self.assertIn("涉及小节：1, 2", out)
        self.assertFalse(cache_directory(self.data).exists())

    def test_hallucinated_chunk_id_is_rejected(self):
        # 模型凭记忆编一个书里没有的 chunk_id：前端 BookLocator 点开会 404，必须挡住。
        quote = {"chunk_id": "chunk_999", "line_range": [1, 2], "text": "原文一"}
        code, out = self._run("step_2", chat=lambda *a, **k: json.dumps(_payload(quote=quote)))
        self.assertEqual(code, 1)
        self.assertIn("chunk_999", out)
        self.assertIn("不在原书", out)
        self.assertIn("未写入缓存", out)
        self.assertFalse(cache_directory(self.data).exists())

    def test_recall_over_limit_is_retried(self):
        # prompt 说最多 3 条；模型写 4 条时校验要拦住并进入重试，不能静默写进缓存。
        from services.step_content import RECALL_MAX_ENTRIES

        line = {"id": "c_a", "line": "提醒一句。"}
        too_many = _payload(recall=[line] * (RECALL_MAX_ENTRIES + 1))
        payloads = iter([too_many, _payload(), _payload()])

        code, out = self._run("step_2", chat=lambda *a, **k: json.dumps(next(payloads)))
        self.assertEqual(code, 0, out)
        self.assertIn("第 2 次尝试", out)
        saved = json.loads((cache_directory(self.data) / "step_2.json").read_text())
        self.assertEqual(len(saved["stepDetail"]["step_v4"]["sections"]), 2)

    def test_next_section_prompt_drops_chunks_already_quoted(self):
        # 小节 1 引用了 chunk_002，小节 2 的候选片段里就不能再出现它。
        prompts = []
        quote = {"chunk_id": "chunk_002", "line_range": [1, 2], "text": "原文一"}

        def fake_chat(messages, system_prompt, **kwargs):
            prompts.append(messages[-1]["content"])
            if len(prompts) == 1:
                return json.dumps(_payload(quote=quote))
            return json.dumps(_payload(quote={"chunk_id": "chunk_003", "line_range": [5, 6],
                                              "text": "for epoch in range(num_epochs):"}))

        code, out = self._run("step_2", chat=fake_chat)
        self.assertEqual(code, 0, out)
        self.assertEqual(len(prompts), 2)
        self.assertIn("[chunk_002]", prompts[0])
        self.assertNotIn("[chunk_002]", prompts[1])
        self.assertNotIn("原文一", prompts[1])
        # 其它候选还在，剔掉一个不等于把池子清空。
        self.assertIn("[chunk_003]", prompts[1])

    def test_prompt_gets_closed_concept_list_for_step(self):
        prompts = []

        def fake_chat(messages, system_prompt, **kwargs):
            prompts.append(system_prompt)
            return json.dumps(_payload())

        code, _ = self._run("step_2", chat=fake_chat)
        self.assertEqual(code, 0)
        # step_2 只有 c_b 是首次出现；c_a 属于 step_1，只在「已教」里，不能进封闭清单。
        closed = prompts[0].split("封闭清单）", 1)[1].split("##", 1)[0]
        self.assertIn("c_b", closed)
        self.assertNotIn("c_a", closed)

    def test_concept_used_by_earlier_section_is_dropped_from_later_prompt(self):
        # c_b 在 step_2 首次出现，但小节 1 已经把它引入了：
        # 小节 2 的封闭清单里不能再出现它，否则模型会换个说法再「首次引入」一遍。
        systems = []

        def fake_chat(messages, system_prompt, **kwargs):
            systems.append(system_prompt)
            if len(systems) == 1:
                return json.dumps(_payload(new_concepts=[{"id": "c_b", "name": "B", "plain": "说人话"}]))
            return json.dumps(_payload())

        code, out = self._run("step_2", chat=fake_chat)
        self.assertEqual(code, 0, out)
        self.assertEqual(len(systems), 2)
        first = systems[0].split("封闭清单）", 1)[1].split("##", 1)[0]
        second = systems[1].split("封闭清单）", 1)[1].split("##", 1)[0]
        self.assertIn("c_b", first)
        self.assertNotIn("c_b", second)
        # 清单被减空时，prompt 必须明说本小节不引入新概念。
        self.assertIn("本小节不引入任何新概念", systems[1])
        self.assertIn("new_concepts 必须是空数组 []", systems[1])

    def test_concept_outside_ledger_is_retried_with_errors(self):
        messages = []
        bad = _payload(new_concepts=[{"id": "c_训练超参数", "name": "训练超参数", "plain": "调参用的数"}])
        payloads = iter([json.dumps(bad), json.dumps(_payload()), json.dumps(_payload())])

        def fake_chat(msgs, system_prompt, **kwargs):
            messages.append(msgs[-1]["content"])
            return next(payloads)

        code, out = self._run("step_2", chat=fake_chat)
        self.assertEqual(code, 0, out)
        # 小节 1：第一次失败 + 一次重试成功；小节 2 一次通过。
        self.assertEqual(len(messages), 3)
        self.assertIn("上一次输出未通过校验", messages[1])
        self.assertIn("不在台账中", messages[1])
        self.assertNotIn("上一次输出未通过校验", messages[2])
        saved = json.loads((cache_directory(self.data) / "step_2.json").read_text())
        self.assertEqual(len(saved["stepDetail"]["step_v4"]["sections"]), 2)

    def test_section_that_never_passes_exits_without_writing(self):
        bad = _payload(new_concepts=[{"id": "c_训练超参数", "name": "训练超参数", "plain": "调参用的数"}])
        code, out = self._run("step_2", chat=lambda *a, **k: json.dumps(bad))
        self.assertEqual(code, 1)
        self.assertIn("小节 1", out)
        self.assertIn("不在台账中", out)
        self.assertIn("未写入缓存", out)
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
