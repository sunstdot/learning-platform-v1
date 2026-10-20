import copy
import importlib
import json
import tempfile
import unittest
from pathlib import Path


def fixture_course():
    return {
        "curriculum_version": 2, "book_id": "build-a-large-language-model-cn",
        "title": "连续学习", "goal": "从零构建一个大语言模型",
        "steps": [{"step_id": "step_1", "title": "认识模型", "prerequisites": [],
                   "new_concepts": ["token"], "reused_concepts": [], "estimated_minutes": 15}],
        "lessons": {"step_1": {
            "curriculum_version": 2, "question": "模型预测什么？", "previous": "第一次学习",
            "outcome": "能解释token", "source_refs": [{"chunk_id": "chunk_003", "title": "1.1 LLM 是什么？", "url": "https://github.com/skindhu/Build-A-Large-Language-Model-CN"}],
            "new_concepts": [{"name": "token", "explanation": "文本片段", "analogy": "拼图块", "first_step": "step_1"}],
            "reused_concepts": [], "workbench": {"command": "python run.py 1", "file": "run.py", "focus": "数据流"},
            "sessions": [{"id": "s1", "title": "预测", "minutes": 15, "explanation": "一次预测下一个token。",
                          "code": "", "expected": "看到概率", "check": {"question": "预测什么？", "options": ["下一个token", "整篇文章"], "answer": 0, "explanation": "逐个生成。"}}],
            "visualization": {"type": "pipeline", "title": "过程"}, "reflection": "今天的疑问", "next_preview": "环境"
        }}
    }


class ContinuousLearningTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec("services.curriculum"), "continuous curriculum service is missing")
        self.service = importlib.import_module("services.curriculum")
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.data = Path(self.temp.name)
        (self.data / "curriculum").mkdir()
        (self.data / "books").mkdir()
        self.course = fixture_course()
        self.book = {"book_id": self.course["book_id"], "chunks": [
            {"id": "chunk_001", "heading": "1.理解大语言模型.md", "level": 1, "content": ""},
            {"id": "chunk_003", "heading": "1.1 LLM 是什么？", "level": 2, "content": "这是本节原文。"},
            {"id": "chunk_004", "heading": "1.2 LLM 的应用", "level": 2, "content": "不相关原文。"},
        ]}
        (self.data / "curriculum/llm-course-v2.json").write_text(json.dumps(self.course, ensure_ascii=False))
        (self.data / "books/build-a-large-language-model-cn.json").write_text(json.dumps(self.book, ensure_ascii=False))

    def test_first_install_archives_old_progress_and_starts_at_lesson_one(self):
        cache = self.data / "cache"
        cache.mkdir()
        old = {"plans": {"old": {"bookId": self.course["book_id"], "goal": self.course["goal"], "currentStepId": "step_17"}}, "activePlanKey": "old"}
        (cache / "plans.json").write_text(json.dumps(old))
        result = self.service.migrate_curriculum(self.data)
        self.assertTrue(result["migrated"])
        self.assertTrue(Path(result["backup"]).is_file())
        index = json.loads((cache / "plans.json").read_text())
        plan = index["plans"][self.service.PLAN_KEY]
        self.assertEqual(plan["currentStepId"], "step_1")
        self.assertEqual(plan["curriculumVersion"], 2)
        self.assertNotIn("old", index["plans"])

    def test_repeat_migration_preserves_answers_and_notes(self):
        self.service.migrate_curriculum(self.data)
        path = self.service.step_cache_dir(self.data) / "step_1.json"
        entry = json.loads(path.read_text())
        entry["aiCache"]["learning"] = {"sessionIndex": 0, "answers": {"s1": 1}, "note": "仍不理解", "completedSessions": []}
        path.write_text(json.dumps(entry))
        self.assertFalse(self.service.migrate_curriculum(self.data)["migrated"])
        self.assertEqual(json.loads(path.read_text())["aiCache"]["learning"]["note"], "仍不理解")

    def test_refresh_content_preserves_progress_but_changes_lesson_body(self):
        self.service.migrate_curriculum(self.data)
        path = self.service.step_cache_dir(self.data) / "step_1.json"
        entry = json.loads(path.read_text())
        entry["aiCache"]["learning"] = {"note": "我的观察"}
        path.write_text(json.dumps(entry))
        self.course["lessons"]["step_1"]["sessions"][0]["explanation"] = "新的说明"
        (self.data / "curriculum/llm-course-v2.json").write_text(json.dumps(self.course))
        self.service.migrate_curriculum(self.data, refresh=True)
        actual = json.loads(path.read_text())
        self.assertEqual(actual["stepDetail"]["sessions"][0]["explanation"], "新的说明")
        self.assertEqual(actual["aiCache"]["learning"]["note"], "我的观察")

    def test_source_resolves_exact_section_and_rejects_traversal(self):
        source = self.service.get_source(self.course["book_id"], "chunk_003", self.data)
        self.assertIn("这是本节原文", source["content"])
        self.assertNotIn("不相关原文", source["content"])
        self.assertIn("cn-Book/", source["url"])
        with self.assertRaises(ValueError):
            self.service.get_source("../../private", "chunk_003", self.data)

    def test_unknown_reference_is_rejected_before_replacing_cache(self):
        broken = copy.deepcopy(self.course)
        broken["lessons"]["step_1"]["source_refs"][0]["chunk_id"] = "missing"
        with self.assertRaisesRegex(ValueError, "missing"):
            self.service.validate_course(broken, self.book)

    def test_split_listing_restores_parent_code_fence_and_book_image(self):
        self.book["chunks"][1]["content"] = '本节代码。\n```python'
        self.book["chunks"].insert(2, {"id": "listing", "heading": "Print the example", "level": 1,
                                      "content": 'print(1)\n```\n<div style="text-align:center">\n    <img src="Image/chapter1/figure1.1.png" />\n</div>'})
        (self.data / "books/build-a-large-language-model-cn.json").write_text(json.dumps(self.book))
        source = self.service.get_source(self.course["book_id"], "listing", self.data)
        self.assertIn("```python\n\n# Print the example\nprint(1)\n```", source["content"])
        self.assertIn("![原书插图](https://raw.githubusercontent.com/", source["content"])
        self.assertNotIn("<div", source["content"])
        self.assertNotIn("    ![", source["content"])
        self.assertIn("/main/Image/", source["content"])
        self.assertNotIn("不相关原文", source["content"])

    def test_tutor_grounds_current_session_without_dumping_other_sections(self):
        context = self.service.build_tutor_context(self.course["book_id"], "step_1", "s1", {"note": "我不确定", "completedSessions": ["s1"]}, self.data)
        self.assertIn("这是本节原文", context)
        self.assertIn("我不确定", context)
        self.assertIn("拼图块", context)
        self.assertNotIn("不相关原文", context)
        self.assertIn("不等于掌握", context)

    def test_reused_terms_must_be_introduced_in_previous_lessons(self):
        broken = copy.deepcopy(self.course)
        broken["lessons"]["step_1"]["reused_concepts"] = [{"name": "QKV", "from_step": "step_8", "reminder": "回顾"}]
        with self.assertRaisesRegex(ValueError, "QKV"):
            self.service.validate_course(broken, self.book)


if __name__ == "__main__":
    unittest.main()
