import unittest

from services import ladder_coach

STATE = {
    "h01": {"status": "done", "artifact": {"part": "h01", "ok": True}, "card": "我以为按频率。实际按首次出现。所以编号无意义。", "card_meta": {"milestone": "M1"}},
    "h02": {"status": "card_only", "artifact": None, "card": "我以为要后移。实际追加即可。所以先定特殊符号。", "card_meta": {"milestone": "M1"}},
    "h03": {"status": "todo", "artifact": None, "card": None, "card_meta": {}},
}


class BuildMessagesTests(unittest.TestCase):
    def test_unknown_action_raises(self):
        with self.assertRaisesRegex(ValueError, "action"):
            ladder_coach.build_messages("nope", "h03", state=STATE)

    def test_unknown_part_raises(self):
        with self.assertRaisesRegex(ValueError, "h99"):
            ladder_coach.build_messages("resume", "h99", state=STATE)

    def test_resume_carries_last_cards_and_current_part(self):
        system, messages = ladder_coach.build_messages("resume", "h03", state=STATE)
        joined = messages[-1]["content"]
        self.assertIn("按首次出现", joined)
        self.assertIn("追加即可", joined)
        self.assertIn("h03", joined)
        self.assertIn("进度不等于掌握", system)

    def test_resume_marks_skipped_parts(self):
        state = dict(STATE)
        state["h02"] = {"status": "skipped", "artifact": {"skipped": True}, "card": None, "card_meta": {}}
        _, messages = ladder_coach.build_messages("resume", "h03", state=state)
        self.assertIn("跳过", messages[-1]["content"])

    def test_diagnose_requires_error_text(self):
        with self.assertRaisesRegex(ValueError, "error"):
            ladder_coach.build_messages("diagnose", "h03", payload={}, state=STATE)

    def test_diagnose_includes_part_files_and_error(self):
        _, messages = ladder_coach.build_messages(
            "diagnose", "h03", payload={"error": "IndexError: list index out of range"}, state=STATE)
        content = messages[-1]["content"]
        self.assertIn("IndexError", content)
        self.assertIn("mylm/tokenizer.py", content)

    def test_quiz_uses_learner_own_cards(self):
        _, messages = ladder_coach.build_messages("quiz", "h02", state=STATE)
        content = messages[-1]["content"]
        self.assertIn("按首次出现", content)
        self.assertIn("追加即可", content)

    def test_quiz_refuses_without_cards(self):
        with self.assertRaisesRegex(ValueError, "卡片"):
            ladder_coach.build_messages("quiz", "h03", state=STATE)

    def test_teachback_asks_for_milestone_cards(self):
        _, messages = ladder_coach.build_messages("teachback", "h02", state=STATE)
        content = messages[-1]["content"]
        self.assertIn("M1", content)
        self.assertIn("外行", content)


if __name__ == "__main__":
    unittest.main()
