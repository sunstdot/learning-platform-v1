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
        # 模拟真实缓存目录已存在：下面的用例会先手写一份文件再让 save_step_v4 覆盖。
        service.cache_directory(self.data).mkdir(parents=True, exist_ok=True)
        self.sections = [{"order": 1, "action": "a", "body": "b", "new_concepts": [], "recall": [],
                          "visual": None, "todo": {"form": "interactive", "reason": "r", "suggestion": "s"},
                          "quote": None, "observable": "o",
                          "verify": {"question": "q", "options": ["x"], "answer": 0, "explanation": "e"}}]

    def test_save_then_load_round_trip(self):
        service.save_step_v4("step_17", self.sections, self.data)
        self.assertEqual(service.load_step_v4("step_17", self.data)["sections"], self.sections)

    def test_save_preserves_existing_user_cache(self):
        path = service.cache_directory(self.data) / "step_17.json"
        path.write_text(json.dumps({"stepDetail": {"learning_radar": {"x": 1}}, "aiCache": {"notes": {"0": "我的笔记"}},
                                    "clientState": {"scroll": 3}}))
        service.save_step_v4("step_17", self.sections, self.data)
        saved = json.loads(path.read_text())
        self.assertEqual(saved["aiCache"]["notes"], {"0": "我的笔记"})
        self.assertEqual(saved["stepDetail"]["learning_radar"], {"x": 1})
        self.assertEqual(saved["clientState"], {"scroll": 3})
        self.assertEqual(saved["stepDetail"]["step_v4"]["content_version"], 4)

    def test_save_twice_overwrites_only_step_v4(self):
        service.save_step_v4("step_17", self.sections, self.data)
        service.save_step_v4("step_17", [], self.data)
        self.assertEqual(service.load_step_v4("step_17", self.data),
                         {"content_version": 4, "sections": []})

    def test_load_returns_none_when_absent(self):
        self.assertIsNone(service.load_step_v4("step_17", self.data))


if __name__ == "__main__":
    unittest.main()
