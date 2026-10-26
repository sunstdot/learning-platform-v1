import json
from pathlib import Path
import tempfile
import unittest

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
