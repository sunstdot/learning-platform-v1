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
