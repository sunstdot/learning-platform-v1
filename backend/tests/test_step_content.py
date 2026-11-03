import unittest

from services.step_content import RECALL_MAX_ENTRIES, validate_section, validate_step_content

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
        "body": "本小节把前面准备好的组件串成一次参数更新。\n\n## 一个具体例子\n\n清梯度后梯度为 0，step 后参数变化 1e-4 量级。",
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

    def test_recall_is_capped_at_three_entries(self):
        # prompt 说了「最多 3 条」，但模型不听话时校验必须拦住，否则照样写进缓存。
        line = {"id": "c_adamw", "line": "提醒一句。"}
        self.assertEqual(validate_section(section(recall=[line] * RECALL_MAX_ENTRIES), LEDGER), [])
        errors = validate_section(section(recall=[line] * (RECALL_MAX_ENTRIES + 1)), LEDGER)
        self.assertTrue(any("recall" in e and str(RECALL_MAX_ENTRIES) in e for e in errors), errors)

    def test_quote_chunk_id_must_exist_in_book(self):
        quote = {"chunk_id": "chunk_001", "line_range": [1, 2], "text": "optimizer.zero_grad()"}
        # 传了书里的 id 集合就校验，真实存在的通过。
        self.assertEqual(
            validate_section(section(quote=quote), LEDGER, valid_chunk_ids={"chunk_001"}), [])
        # 编出来的 id 会让前端 BookLocator 点开 404，必须报错。
        errors = validate_section(
            section(quote={**quote, "chunk_id": "chunk_999"}), LEDGER, valid_chunk_ids={"chunk_001"})
        self.assertTrue(any("chunk_999" in e and "不在原书" in e for e in errors), errors)
        # 不传就跳过，保持向后兼容。
        self.assertEqual(validate_section(section(quote={**quote, "chunk_id": "chunk_999"}), LEDGER), [])

    def test_step_content_passes_valid_chunk_ids_down(self):
        sections = [section(1), section(2, quote={"chunk_id": "chunk_777", "text": "x = 1"})]
        errors = validate_step_content(sections, LEDGER, valid_chunk_ids={"chunk_001"})
        self.assertTrue(any("chunk_777" in e and "不在原书" in e for e in errors), errors)


class DesignDecisionTests(unittest.TestCase):
    """钉住 Task 4 的两处裁决，避免后续任务无意识改回去。"""

    def test_visual_without_todo_key_is_valid(self):
        visual = {"kind": "state_compare", "params": {"steps": ["a", "b"]}}
        payload = section(visual=visual)
        payload.pop("todo")
        self.assertEqual(validate_section(payload, LEDGER), [])

    def test_missing_visual_params_reported_exactly_once(self):
        visual = {"kind": "state_compare", "title": "t", "question": "q", "params": {}}
        errors = validate_section(section(visual=visual, todo=None), LEDGER)
        self.assertEqual(len([e for e in errors if "缺少参数" in e]), 1)


class BadShapeTests(unittest.TestCase):
    """输入来自 LLM：形状不对要报错，不能抛异常丢光已收集的错误。"""

    def test_non_string_concept_name_does_not_raise(self):
        errors = validate_section(section(new_concepts=[{"id": "c_a", "name": 123, "plain": "p"}]), LEDGER)
        self.assertTrue(any("字符串 name" in e for e in errors))

    def test_unhashable_chunk_id_does_not_raise(self):
        quote = {"chunk_id": ["chunk_001"], "text": "a = 1"}
        errors = validate_step_content([section(1, quote=quote), section(2, quote=quote)], LEDGER)
        self.assertTrue(any("chunk_id" in e for e in errors))

    def test_empty_quote_text_cannot_bypass_dedup(self):
        for text in ("", "   ", ["optimizer.zero_grad()"]):
            errors = validate_section(section(quote={"chunk_id": "chunk_001", "text": text}), LEDGER)
            self.assertTrue(any("quote.text" in e for e in errors), text)

    def test_empty_visual_dict_reports_missing_kind(self):
        errors = validate_section(section(visual={}, todo=None), LEDGER)
        self.assertTrue(any("未知的 visual.kind" in e for e in errors))
        self.assertFalse(any("必须写 todo" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
