import unittest

from prompts.content_orchestration import get_orchestration_prompt
from prompts.task_decomposition import get_task_decomposition_prompt
from services.step_detail import _build_step_info, _format_chunks_for_prompt, filter_chunks_by_priority


class StepDetailSelectionTests(unittest.TestCase):
    def test_learning_history_distinguishes_covered_from_mastered(self):
        step = {"title": "训练循环", "type": "coding", "objective": "训练 GPT", "key_concepts": ["AdamW"]}
        history = [{
            "step_id": "step_16",
            "title": "实现损失计算",
            "status": "covered",
            "concepts": ["交叉熵"],
            "taught_points": ["交叉熵比较 logits 与目标 token。"],
            "taught_actions": ["计算困惑度"],
            "explained_actions": ["计算困惑度"],
            "artifact": "loss.py",
            "past_questions": ["困惑度如何解释？"],
        }]

        info = _build_step_info(step, learning_context=history)

        self.assertIn("用户确认已学过：实现损失计算", info)
        self.assertIn("实际课程涉及：交叉熵；计算困惑度", info)
        self.assertIn("课程讲解要点：交叉熵比较 logits 与目标 token。", info)
        self.assertIn("AI 曾详细讲解：计算困惑度", info)
        self.assertIn("曾提问（不代表仍未掌握）：困惑度如何解释？", info)
        self.assertNotIn("已掌握", info)

    def test_optional_tip_blocks_are_excluded_from_course_context(self):
        chunks = [{
            "heading": "LoRA",
            "content": "核心定义。\n\n> [!TIP]\n>\n> **个人思考：** 想象一个工具箱。\n\n数学解释。",
        }]

        formatted = _format_chunks_for_prompt(chunks, include_tips=False)

        self.assertIn("核心定义", formatted)
        self.assertIn("数学解释", formatted)
        self.assertNotIn("工具箱", formatted)

    def test_learning_context_identifies_defined_code_without_claiming_user_file_exists(self):
        step = {"title": "预训练", "type": "coding", "objective": "运行训练循环"}
        history = [{"status": "covered", "title": "损失计算", "artifact": "evaluation.py",
                    "code_definitions": ["calc_loss_loader(data_loader, model, device)"]}]

        info = _build_step_info(step, learning_context=history)

        self.assertIn("课程示例中定义：calc_loss_loader(data_loader, model, device)", info)
        self.assertIn("不代表用户本地文件已创建", info)

    def test_explicit_chapter_reference_selects_its_listing(self):
        chunks = [
            {
                "id": "early",
                "heading": "Listing 2.1 Tokenizer",
                "chapter_path": ["Chapter 2", "2.2 Tokenization"],
                "content": "unrelated",
                "content_type": "example",
            },
            {
                "id": "section",
                "heading": "5.2 训练 LLM",
                "chapter_path": ["5.在无标记数据集上进行预训练"],
                "content": "training overview",
                "content_type": "concept",
            },
            {
                "id": "listing",
                "heading": "Listing 5.3 The main function for pretraining LLMs",
                "chapter_path": ["5.在无标记数据集上进行预训练", "5.2 训练 LLM"],
                "content": "def train_model_simple(): pass",
                "content_type": "example",
            },
        ]

        selected = filter_chunks_by_priority(
            "coding",
            chunks,
            step_title="实现 GPT 预训练主循环",
            chapter_refs=["5.在无标记数据集上进行预训练.md - 5.2 训练 LLM"],
            acceptance_criteria=["实现 Listing 5.3（train_model_simple）"],
        )

        self.assertEqual([chunk["id"] for chunk in selected["core"]], ["listing"])
        self.assertEqual([chunk["id"] for chunk in selected["understand"]], ["section"])

    def test_step_info_distinguishes_prior_and_new_concepts(self):
        step = {
            "title": "实现 GPT 预训练主循环",
            "type": "coding",
            "objective": "能够完成训练",
            "key_concepts": ["GPTModel", "AdamW优化器", "周期性评估"],
            "deliverable": "pretrain.py",
        }
        previous_steps = [
            {
                "step_id": "step_15",
                "title": "组装 GPTModel",
                "key_concepts": ["GPTModel", "logits"],
                "deliverable": "gpt_model.py",
            }
        ]

        info = _build_step_info(step, previous_steps=previous_steps)

        self.assertIn("课程先修概念（不代表用户已掌握）：GPTModel、logits", info)
        self.assertIn("本步新增概念：AdamW优化器、周期性评估", info)
        self.assertIn("可复用产物：gpt_model.py", info)


class OrchestrationPromptTests(unittest.TestCase):
    def test_normal_prompt_keeps_analogy_optional_and_steps_short(self):
        system_prompt, _ = get_orchestration_prompt("step", "chunks", detail_level="normal")

        self.assertIn("4-7 步", system_prompt)
        self.assertIn("类比是可选项", system_prompt)
        self.assertNotIn("8-15 步", system_prompt)
        self.assertNotIn("一个直觉性的类比（帮助零基础理解）", system_prompt)

    def test_detailed_prompt_increases_depth_without_restoring_long_step_count(self):
        system_prompt, user_prompt = get_orchestration_prompt(
            "step", "chunks", detail_level="detailed"
        )

        self.assertIn("5-8 步", system_prompt)
        self.assertIn("5-8 步", user_prompt)
        self.assertNotIn("10-20 步", system_prompt + user_prompt)

    def test_plan_prompt_requires_continuity_metadata(self):
        system_prompt, _ = get_task_decomposition_prompt("goal", "toc")

        self.assertIn("introduced_concepts", system_prompt)
        self.assertIn("assumed_mastered", system_prompt)
        self.assertIn("input_artifacts", system_prompt)
        self.assertIn("bridge_from_previous", system_prompt)
        self.assertIn("不要在进入后续阶段后又返回补基础能力", system_prompt)


if __name__ == "__main__":
    unittest.main()
