import unittest

from prompts.chat_tutor import get_chat_tutor_system_prompt
from scripts.generate_autopilot import build_user_prompt


class ChatTutorPromptTests(unittest.TestCase):
    def test_chat_prompt_uses_covered_history_without_assuming_mastery(self):
        prompt = get_chat_tutor_system_prompt(
            "训练循环", "训练 GPT",
            learning_context=[{"step_id": "step_16", "title": "损失计算", "status": "covered", "concepts": ["交叉熵"]}],
        )

        self.assertIn("用户确认已学过：损失计算", prompt)
        self.assertIn("交叉熵", prompt)
        self.assertIn("不等于已经掌握", prompt)

    def test_system_prompt_does_not_force_beginner_analogy(self):
        prompt = get_chat_tutor_system_prompt("训练循环", "跑通一次训练")

        self.assertIn("不要重复完整讲解已学概念", prompt)
        self.assertIn("类比不是固定环节", prompt)
        self.assertNotIn("必须先用括号解释", prompt)

    def test_batch_autopilot_uses_incremental_structure(self):
        prompt = build_user_prompt(
            [
                {"action": "实现 GPTModel", "detail": "完整模型"},
                {"action": "创建 AdamW", "detail": "配置优化器"},
            ],
            1,
        )

        self.assertIn("本步新增", prompt)
        self.assertIn("只给出本步新增或修改的代码", prompt)
        self.assertNotIn("先用一个生活化类比", prompt)
        self.assertNotIn("完整模型", prompt)


if __name__ == "__main__":
    unittest.main()
