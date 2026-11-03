"""step_17 已生成内容的回归测试：把「同一 Step 内原书引用不重复」固化下来。

数据来源是生成脚本的产物（stepDetail.step_v4），不是手写 fixture。
重新生成 step_17 后如果出现撞车、概念重复引入或 recall 超限，这里会先失败。
"""
import json
import unittest
from collections import Counter

from services.course_refinement import DATA_DIR, load_step_v4
from services.concepts import load_ledger
from services.step_content import RECALL_MAX_ENTRIES, validate_step_content

BOOK_ID = "build-a-large-language-model-cn"


class Step17ContentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = load_step_v4("step_17", DATA_DIR)
        if cls.payload is None:
            raise unittest.SkipTest("step_17 尚未生成，先运行 scripts/generate_step_v4.py step_17")
        cls.sections = cls.payload["sections"]
        cls.ledger = load_ledger(BOOK_ID, DATA_DIR)
        cls.book_ids = {c["id"] for c in json.loads((DATA_DIR / "books" / f"{BOOK_ID}.json").read_text())["chunks"]}

    def test_sections_pass_full_validation(self):
        errors = validate_step_content(self.sections, self.ledger, current_step="step_17", valid_chunk_ids=self.book_ids)
        self.assertEqual(errors, [])

    def test_book_quotes_are_not_shared_between_sections(self):
        chunk_ids = [s["quote"]["chunk_id"] for s in self.sections if s.get("quote")]
        self.assertGreater(len(chunk_ids), 0, "至少应有几处原书引用")
        duplicated = [cid for cid, n in Counter(chunk_ids).items() if n > 1]
        self.assertEqual(duplicated, [], f"这些 chunk 被多个小节重复引用：{duplicated}")

    def test_each_concept_is_introduced_at_most_once(self):
        names = [c["name"] for s in self.sections for c in s.get("new_concepts", [])]
        repeated = {name: n for name, n in Counter(names).items() if n > 1}
        self.assertEqual(repeated, {}, f"这些概念被当作新概念重复引入：{repeated}")

    def test_recall_stays_within_limit(self):
        for section in self.sections:
            self.assertLessEqual(len(section.get("recall", [])), RECALL_MAX_ENTRIES, f"小节 {section['order']} recall 超限")

    def test_every_section_has_todo_and_no_visual(self):
        for section in self.sections:
            self.assertIsNone(section.get("visual"), f"小节 {section['order']} 本阶段不应有 visual")
            self.assertIn(section["todo"]["form"], {"interactive", "video", "diagram", "animation"})


if __name__ == "__main__":
    unittest.main()
