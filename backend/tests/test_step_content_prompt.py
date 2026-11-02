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
