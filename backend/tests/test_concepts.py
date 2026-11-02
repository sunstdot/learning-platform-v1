import unittest

from services.concepts import build_ledger, learned_before, find_concept

BOOK = {"book_id": "b", "chunks": [
    {"id": "chunk_001", "heading": "1.1 前向", "content": "前向传播把输入变成 logits。"},
    {"id": "chunk_002", "heading": "5.2 训练 LLM", "content": "AdamW 是 Adam 的权重衰减修正版。"},
]}
COURSE = {"steps": [
    {"step_id": "step_1", "key_concepts": ["前向传播"]},
    {"step_id": "step_2", "key_concepts": ["AdamW 优化器"]},
]}


class LedgerTests(unittest.TestCase):
    def test_first_step_taken_from_key_concepts(self):
        ledger = build_ledger(BOOK, COURSE)
        adamw = find_concept("AdamW", ledger)
        self.assertEqual(adamw["first_step"], "step_2")
        self.assertEqual(adamw["book_ref"]["chunk_id"], "chunk_002")

    def test_concept_name_normalized_and_aliased(self):
        ledger = build_ledger(BOOK, COURSE)
        self.assertIsNotNone(find_concept("AdamW优化器", ledger))
        self.assertIsNotNone(find_concept("adamw", ledger))

    def test_learned_before_excludes_current_step(self):
        ledger = build_ledger(BOOK, COURSE)
        self.assertEqual([c["name"] for c in learned_before("step_2", ledger)], ["前向传播"])
        self.assertEqual(learned_before("step_1", ledger), [])

    def test_unknown_step_treats_everything_as_learned(self):
        ledger = build_ledger(BOOK, COURSE)
        self.assertEqual(len(learned_before("step_99", ledger)), 2)

    def test_book_ref_is_none_when_no_chunk_mentions_the_concept(self):
        course = {"steps": [{"step_id": "step_1", "key_concepts": ["不存在的概念"]}]}
        self.assertIsNone(build_ledger(BOOK, course)["concepts"][0]["book_ref"])

    def test_plain_is_a_real_sentence_from_the_book(self):
        ledger = build_ledger(BOOK, COURSE)
        self.assertIn("权重衰减", find_concept("AdamW", ledger)["plain"])


if __name__ == "__main__":
    unittest.main()
