import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from services import ladder

EXPECTED_IDS = [f"h{i:02d}" for i in range(1, 31)]
MILESTONES = ["M1", "M2", "M3", "M4", "M5", "M6"]


class LadderDataTests(unittest.TestCase):
    def setUp(self):
        self.parts = ladder.load_parts()

    def test_thirty_parts_in_fixed_order(self):
        self.assertEqual([p["id"] for p in self.parts["parts"]], EXPECTED_IDS)

    def test_every_milestone_has_parts_and_one_checkpoint(self):
        for milestone in MILESTONES:
            owned = [p for p in self.parts["parts"] if p["milestone"] == milestone]
            self.assertGreaterEqual(len(owned), 3, milestone)
            checks = [p for p in owned if p.get("checkpoint")]
            self.assertEqual(len(checks), 1, milestone)
            self.assertEqual(owned[-1]["id"], checks[0]["id"])

    def test_m1_parts_are_complete(self):
        for part in self.parts["parts"][:5]:
            for key in ("product", "gap", "files", "write_lines", "scaffold",
                        "predict", "run", "compare", "refs", "done"):
                self.assertIn(key, part, f'{part["id"]} 缺少 {key}')
            self.assertLessEqual(part["write_lines"], 20)

    def test_h22_part_is_complete(self):
        part = next(p for p in self.parts["parts"] if p["id"] == "h22")
        for key in ("product", "gap", "files", "write_lines", "scaffold",
                    "predict", "run", "compare", "refs", "done"):
            self.assertIn(key, part, f'h22 缺少 {key}')
        detail = ladder.part_detail("h22", {})
        self.assertEqual(detail["run"]["command"], "python3 mylm/run_part.py h22")
        self.assertTrue(detail["done"]["checks"])

    def test_every_part_has_a_core_ref(self):
        for part in self.parts["parts"]:
            roles = [ref["role"] for ref in part["refs"]]
            self.assertIn("core", roles, part["id"])

    def test_album_prompt_is_fixed(self):
        self.assertEqual(self.parts["album_prompt"], "Every effort moves you")


class LadderValidationTests(unittest.TestCase):
    def setUp(self):
        self.parts = json.loads(json.dumps(ladder.load_parts()))
        self.refinements = json.loads(
            (Path(__file__).resolve().parents[1] /
             "data/curriculum/llm-course-refinements.json").read_text(encoding="utf-8"))

    def test_valid_data_passes(self):
        ladder.validate_parts(self.parts, self.refinements)

    def test_unknown_step_is_rejected(self):
        self.parts["parts"][0]["refs"][0]["step_id"] = "step_999"
        with self.assertRaisesRegex(ValueError, "step_999"):
            ladder.validate_parts(self.parts, self.refinements)

    def test_unknown_action_order_is_rejected(self):
        self.parts["parts"][0]["refs"][0]["action_order"] = 99
        with self.assertRaisesRegex(ValueError, "action_order"):
            ladder.validate_parts(self.parts, self.refinements)

    def test_unknown_milestone_is_rejected(self):
        self.parts["parts"][0]["milestone"] = "M7"
        with self.assertRaisesRegex(ValueError, "h01") as ctx:
            ladder.validate_parts(self.parts, self.refinements)
        self.assertIn("M7", str(ctx.exception))

    def test_missing_core_ref_is_rejected(self):
        for ref in self.parts["parts"][0]["refs"]:
            ref["role"] = "lookup"
        with self.assertRaisesRegex(ValueError, "core"):
            ladder.validate_parts(self.parts, self.refinements)

    def test_part_order_change_is_rejected(self):
        self.parts["parts"][0], self.parts["parts"][1] = self.parts["parts"][1], self.parts["parts"][0]
        with self.assertRaisesRegex(ValueError, "顺序"):
            ladder.validate_parts(self.parts, self.refinements)

    def test_write_lines_over_twenty_is_rejected(self):
        self.parts["parts"][0]["write_lines"] = 35
        with self.assertRaisesRegex(ValueError, "write_lines"):
            ladder.validate_parts(self.parts, self.refinements)


class LadderViewTests(unittest.TestCase):
    def setUp(self):
        self.parts = ladder.load_parts()
        self.state = {f"h{i:02d}": {"status": "todo", "artifact": None, "card": None, "card_meta": {}}
                      for i in range(1, 31)}

    def test_overview_marks_status(self):
        self.state["h03"] = {"status": "card_only", "artifact": None, "card": "x", "card_meta": {}}
        view = ladder.overview(self.state)
        by_id = {p["id"]: p for p in view["parts"]}
        self.assertEqual(by_id["h03"]["status"], "card_only")
        self.assertEqual(by_id["h01"]["status"], "todo")
        self.assertEqual(len(view["milestones"]), 6)
        self.assertEqual(view["album_prompt"], "Every effort moves you")

    def test_current_part_is_first_unfinished(self):
        self.assertEqual(ladder.overview(self.state)["current_part"], "h01")
        self.state["h01"] = {"status": "done", "artifact": {"ok": True}, "card": "c", "card_meta": {}}
        self.state["h02"] = {"status": "skipped", "artifact": {"skipped": True}, "card": None, "card_meta": {}}
        self.assertEqual(ladder.overview(self.state)["current_part"], "h03")

    def test_current_part_none_when_all_done(self):
        for key in self.state:
            self.state[key] = {"status": "done", "artifact": {"ok": True}, "card": None, "card_meta": {}}
        self.assertIsNone(ladder.overview(self.state)["current_part"])

    def test_overview_lists_last_three_cards(self):
        for i, part in enumerate(["h01", "h02", "h03", "h04"]):
            self.state[part] = {"status": "card_only", "artifact": None, "card": f"卡{part}", "card_meta": {}}
        cards = ladder.overview(self.state)["cards"]
        self.assertEqual([c["part"] for c in cards], ["h02", "h03", "h04"])

    def test_part_detail_carries_artifact(self):
        self.state["h01"] = {"status": "done", "artifact": {"part": "h01", "ok": True}, "card": None, "card_meta": {}}
        detail = ladder.part_detail("h01", self.state)
        self.assertTrue(detail["artifact"]["ok"])

    def test_part_detail_inlines_core_refs(self):
        detail = ladder.part_detail("h01", self.state)
        self.assertEqual(detail["id"], "h01")
        self.assertEqual(detail["status"], "todo")
        core = [r for r in detail["refs"] if r["role"] == "core"]
        self.assertGreaterEqual(len(core), 1)
        for ref in core:
            self.assertTrue(ref["action"])
            self.assertTrue(ref["concise"])
            self.assertIn("illustration", ref)

    def test_lookup_ref_has_no_body(self):
        detail = ladder.part_detail("h02", self.state)
        lookups = [r for r in detail["refs"] if r["role"] == "lookup"]
        self.assertEqual(len(lookups), 1)
        self.assertNotIn("concise", lookups[0])
        self.assertIn("url", lookups[0])

    def test_unknown_part_raises(self):
        with self.assertRaisesRegex(ValueError, "h99"):
            ladder.part_detail("h99", self.state)

    def test_bad_ref_names_the_part_instead_of_raising_keyerror(self):
        # 数据被改坏时，接口应当回一句带零件编号的 404，而不是 500。
        broken = json.loads(json.dumps(self.parts))
        broken["parts"][0]["refs"][0]["step_id"] = "step_999"
        with mock.patch.object(ladder, "load_parts", return_value=broken):
            with self.assertRaises(ValueError) as ctx:
                ladder.part_detail("h01", self.state)
        self.assertIn("h01", str(ctx.exception))
        self.assertIn("step_999", str(ctx.exception))

    def test_bad_action_order_names_the_part(self):
        broken = json.loads(json.dumps(self.parts))
        broken["parts"][0]["refs"][0]["action_order"] = 99
        with mock.patch.object(ladder, "load_parts", return_value=broken):
            with self.assertRaises(ValueError) as ctx:
                ladder.part_detail("h01", self.state)
        self.assertIn("h01", str(ctx.exception))
        self.assertIn("action_order", str(ctx.exception))

    def test_refinements_are_cached(self):
        # 几 MB 的正文不重复读盘：同一个进程里只解析一次。
        first = ladder._refinements()
        self.assertIs(first, ladder._refinements())

    def test_state_for_missing_part_does_not_share_default(self):
        first = ladder._state_for("h99", {})
        first["status"] = "done"
        second = ladder._state_for("h98", {})
        self.assertEqual(second["status"], "todo")
        self.assertIsNot(first, second)
        self.assertEqual(sorted(second), ["artifact", "card", "card_meta", "status"])
