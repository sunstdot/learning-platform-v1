import unittest
from unittest import mock

from prompts.step_content import get_section_prompt
from services.step_content import RECALL_MAX_ENTRIES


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

    def test_prompt_forbids_empty_visual_object(self):
        # 校验器把 {} 判为「填了但没填对」，prompt 必须显式禁止。
        system, _ = get_section_prompt({"step_id": "s", "title": "t", "type": "coding", "objective": "o"}, {"order": 1, "action": "a"}, [], "")
        self.assertIn("绝不能写成 {}", system)

    def test_prompt_lists_all_todo_forms(self):
        system, _ = get_section_prompt({"step_id": "s", "title": "t", "type": "coding", "objective": "o"}, {"order": 1, "action": "a"}, [], "")
        for form in ("interactive", "video", "diagram", "animation"):
            self.assertIn(form, system)

    def test_prompt_states_concept_first_step_rule(self):
        system, _ = get_section_prompt({"step_id": "step_9", "title": "t", "type": "coding", "objective": "o"}, {"order": 1, "action": "a"}, [], "")
        self.assertIn("first_step 必须正好是 step_9", system)
        self.assertIn("只能放进 recall", system)

    def test_prompt_keeps_suffix_only_concept_name(self):
        # normalize() 对「优化器」这类整体即后缀的名字保留原样，prompt 不能教模型删成空。
        system, _ = get_section_prompt({"step_id": "s", "title": "t", "type": "coding", "objective": "o"}, {"order": 1, "action": "a"}, [], "")
        self.assertIn("保留原名", system)

    def test_prompt_requires_non_empty_plain(self):
        system, _ = get_section_prompt({"step_id": "s", "title": "t", "type": "coding", "objective": "o"}, {"order": 1, "action": "a"}, [], "")
        self.assertIn("plain 必须是非空字符串", system)

    def test_allowed_new_lists_closed_concept_ids(self):
        allowed = [{"id": "c_预训练循环", "name": "预训练循环"},
                   {"id": "c_adamw", "name": "AdamW优化器"}]
        system, _ = get_section_prompt(
            {"step_id": "step_17", "title": "训练循环", "type": "coding", "objective": "o"},
            {"order": 1, "action": "a"}, [], "", allowed_new=allowed)
        for concept in allowed:
            self.assertIn(concept["id"], system)
        self.assertIn("封闭清单", system)
        self.assertIn("只能取自", system)
        # 清单外的术语（含后续步骤才教的概念）只能写进 body，不能进 new_concepts/recall。
        self.assertIn("后面步骤", system)
        self.assertIn("绝不能进 new_concepts", system)
        self.assertIn("也不能进 recall", system)

    def test_allowed_new_empty_says_no_new_concepts(self):
        system, _ = get_section_prompt(
            {"step_id": "step_2", "title": "t", "type": "coding", "objective": "o"},
            {"order": 1, "action": "a"}, [], "", allowed_new=[])
        self.assertIn("封闭清单", system)
        self.assertIn("本小节不引入任何新概念", system)
        self.assertIn("new_concepts 必须是空数组 []", system)

    def test_empty_allowed_new_sends_everything_to_body_or_recall(self):
        # 前面的小节已经把清单用光：本小节只能讲实现细节，概念要么进 recall 要么进 body。
        system, _ = get_section_prompt(
            {"step_id": "step_17", "title": "训练循环", "type": "coding", "objective": "o"},
            {"order": 2, "action": "a"}, [{"id": "c_adamw", "name": "AdamW优化器"}],
            "", allowed_new=[])
        self.assertIn("body", system)
        self.assertIn("recall", system)
        # 空清单不能顺带把「后面步骤才教的概念」也漏进来。
        self.assertIn("绝不能进 new_concepts", system)

    def test_prompt_limits_recall_to_three_entries(self):
        system, _ = get_section_prompt(
            {"step_id": "s", "title": "t", "type": "coding", "objective": "o"},
            {"order": 1, "action": "a"}, [], "")
        self.assertIn(f"最多 {RECALL_MAX_ENTRIES} 条", system)
        self.assertIn("只挑", system)
        self.assertIn("最相关", system)

    def test_recall_limit_comes_from_the_validator_constant(self):
        # 数字只能有一处来源：校验器的 RECALL_MAX_ENTRIES。
        # 改常量时 prompt 必须跟着变，否则模型写 4 条会被校验拒掉却不知道原因。
        with mock.patch("prompts.step_content.RECALL_MAX_ENTRIES", 7):
            system, _ = get_section_prompt(
                {"step_id": "s", "title": "t", "type": "coding", "objective": "o"},
                {"order": 1, "action": "a"}, [], "")
        self.assertIn("最多 7 条", system)

    def test_without_allowed_new_no_closed_list(self):
        # 不传 allowed_new 时保持旧行为，不能凭空挤出空清单。
        system, _ = get_section_prompt(
            {"step_id": "s", "title": "t", "type": "coding", "objective": "o"},
            {"order": 1, "action": "a"}, [], "")
        self.assertNotIn("封闭清单", system)


if __name__ == "__main__":
    unittest.main()
