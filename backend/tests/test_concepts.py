import json
import unittest
from pathlib import Path

from services.concepts import build_ledger, learned_before, find_concept, load_ledger

DATA = Path(__file__).resolve().parents[1] / "data"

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

    def test_find_concept_matches_declared_aliases(self):
        ledger = {"step_order": ["step_1"], "concepts": [
            {"id": "c_梯度裁剪", "name": "梯度裁剪", "aliases": ["梯度归一化", "gradient clipping"],
             "first_step": "step_1", "plain": "x", "book_ref": None},
        ]}
        self.assertEqual(find_concept("梯度归一化", ledger)["id"], "c_梯度裁剪")
        self.assertEqual(find_concept("GradientClIPping", ledger)["id"], "c_梯度裁剪")
        self.assertIsNone(find_concept("梯度消失", ledger))

    def test_learned_before_excludes_current_step(self):
        ledger = build_ledger(BOOK, COURSE)
        self.assertEqual([c["name"] for c in learned_before("step_2", ledger)], ["前向传播"])
        self.assertEqual(learned_before("step_1", ledger), [])

    def test_unknown_step_treats_everything_as_learned(self):
        ledger = build_ledger(BOOK, COURSE)
        self.assertEqual(len(learned_before("step_99", ledger)), 2)

    def test_concept_with_unknown_first_step_is_not_learned_early(self):
        ledger = {"step_order": ["step_1", "step_2"], "concepts": [
            {"id": "c_x", "name": "x", "aliases": [], "first_step": "step_99", "plain": "x", "book_ref": None},
        ]}
        self.assertEqual(learned_before("step_2", ledger), [])

    def test_book_ref_is_none_when_no_chunk_mentions_the_concept(self):
        course = {"steps": [{"step_id": "step_1", "key_concepts": ["不存在的概念"]}]}
        concept = build_ledger(BOOK, course)["concepts"][0]
        self.assertIsNone(concept["book_ref"])
        self.assertIsNone(concept["plain"])

    def test_plain_and_book_ref_are_always_in_sync(self):
        ledger = build_ledger(BOOK, COURSE)
        for concept in ledger["concepts"]:
            self.assertEqual(concept["plain"] is None, concept["book_ref"] is None, concept["name"])

    def test_plain_is_a_real_sentence_from_the_book(self):
        ledger = build_ledger(BOOK, COURSE)
        self.assertIn("权重衰减", find_concept("AdamW", ledger)["plain"])

    def test_suffix_only_concept_name_is_kept(self):
        course = {"steps": [{"step_id": "step_1", "key_concepts": ["优化器"]}]}
        concept = build_ledger(BOOK, course)["concepts"][0]
        self.assertEqual(concept["id"], "c_优化器")
        self.assertIsNotNone(find_concept("优化器", build_ledger(BOOK, course)))

    def test_code_and_anchor_lines_are_not_used_as_plain(self):
        book = {"book_id": "b", "chunks": [
            {"id": "chunk_001", "heading": "h", "content": "torch.save(model.state_dict(), \"m.pt\")\n\n"},
            {"id": "chunk_002", "heading": "h", "content": "见附录 A.1.3 的说明。保存模型时调用 torch.save。"},
        ]}
        ledger = build_ledger(book, {"steps": [{"step_id": "step_1", "key_concepts": ["torch.save"]}]})
        concept = ledger["concepts"][0]
        self.assertEqual(concept["book_ref"]["chunk_id"], "chunk_002")
        self.assertNotIn("state_dict", concept["plain"])

    def test_line_with_comment_marker_is_not_plain(self):
        """只在一行带 #H 注释的代码里出现时，plain 必须是 None 而不是那行代码。"""
        code = "attn_scores.masked_fill_(mask_bool, -torch.inf)           #H"
        book = {"book_id": "b", "chunks": [{"id": "chunk_001", "heading": "h", "content": code}]}
        concept = build_ledger(book, {"steps": [{"step_id": "step_1", "key_concepts": ["masked_fill"]}]})["concepts"][0]
        self.assertIsNone(concept["plain"])
        self.assertIsNone(concept["book_ref"])


class RealLedgerTests(unittest.TestCase):
    def test_every_key_concept_resolves_in_generated_ledger(self):
        ledger = load_ledger("build-a-large-language-model-cn", DATA)
        course = json.loads((DATA / "curriculum" / "llm-course-original.json").read_text(encoding="utf-8"))
        missing = [
            raw
            for step in course["steps"]
            for raw in step.get("key_concepts", [])
            if find_concept(raw, ledger) is None
        ]
        self.assertEqual(missing, [])

    def test_load_ledger_rejects_mismatched_book_id(self):
        with self.assertRaises(ValueError):
            load_ledger("some-other-book", DATA)


if __name__ == "__main__":
    unittest.main()
