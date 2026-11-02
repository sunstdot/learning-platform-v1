import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from services import learner_state


def write_artifact(folder, part, payload):
    (folder / "artifacts").mkdir(parents=True, exist_ok=True)
    (folder / "artifacts" / f"{part}.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def write_card(folder, part, body="我以为 A。\n实际 B。\n所以 C。"):
    (folder / "cards").mkdir(parents=True, exist_ok=True)
    (folder / "cards" / f"{part}.md").write_text(
        f"---\npart: {part}\nmilestone: M1\nskipped: false\n---\n{body}", encoding="utf-8")


class LearnerStateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "artifacts").mkdir()
        (self.root / "cards").mkdir()

    def state(self):
        return learner_state.read_part_state(self.root)

    def test_done_requires_ok_true(self):
        write_artifact(self.root, "h01", {"part": "h01", "ok": True, "checks": {}})
        self.assertEqual(self.state()["h01"]["status"], "done")

    def test_ok_false_is_not_done(self):
        write_artifact(self.root, "h01", {"part": "h01", "ok": False, "checks": {}})
        self.assertEqual(self.state()["h01"]["status"], "todo")

    def test_card_without_artifact(self):
        write_card(self.root, "h02")
        self.assertEqual(self.state()["h02"]["status"], "card_only")

    def test_skipped_wins_over_ok(self):
        write_artifact(self.root, "h03", {"part": "h03", "ok": True, "skipped": True})
        self.assertEqual(self.state()["h03"]["status"], "skipped")

    def test_missing_everything_is_todo(self):
        self.assertEqual(self.state()["h04"]["status"], "todo")

    def test_unreadable_artifact_is_todo_not_crash(self):
        (self.root / "artifacts" / "h05.json").write_text("{not json", encoding="utf-8")
        state = self.state()
        self.assertEqual(state["h05"]["status"], "todo")
        self.assertIsNone(state["h05"]["artifact"])

    def test_non_object_artifact_is_todo_not_crash(self):
        (self.root / "artifacts" / "h06.json").write_text("[1, 2, 3]", encoding="utf-8")
        state = self.state()
        self.assertEqual(state["h06"]["status"], "todo")
        self.assertIsNone(state["h06"]["artifact"])

    def test_card_meta_is_parsed(self):
        write_card(self.root, "h02")
        self.assertEqual(self.state()["h02"]["card_meta"]["milestone"], "M1")

    def test_write_card_persists_body_and_metadata(self):
        saved = learner_state.write_card(
            "h22", "我以为 backward 会改参数。\n实际只写梯度。\n所以还要 step。", "M5", self.root)
        state = self.state()["h22"]
        self.assertEqual(state["status"], "card_only")
        self.assertEqual(state["card"], saved["card"])
        self.assertIn("所以还要 step", state["card"])
        self.assertEqual(state["card_meta"]["part"], "h22")
        self.assertEqual(state["card_meta"]["milestone"], "M5")
        self.assertEqual(state["card_meta"]["skipped"], "false")
        self.assertIn("at", state["card_meta"])

    def test_write_card_rejects_blank_or_oversized_text(self):
        for text in ("  \n", "x" * 4001):
            with self.subTest(length=len(text)):
                with self.assertRaises(ValueError):
                    learner_state.write_card("h22", text, "M5", self.root)

    def test_write_card_rejects_unknown_part(self):
        with self.assertRaises(ValueError):
            learner_state.write_card("../h22", "内容", "M5", self.root)

    def test_all_thirty_parts_present(self):
        self.assertEqual(len(self.state()), 30)


class ResolveDirTests(unittest.TestCase):
    def test_env_override(self):
        with mock.patch.dict("os.environ", {"MYLM_DIR": "/tmp/custom-mylm"}):
            self.assertEqual(str(learner_state.resolve_mylm_dir()), "/tmp/custom-mylm")

    def test_default_points_at_repo_workbench(self):
        with mock.patch.dict("os.environ", {}, clear=True):
            path = learner_state.resolve_mylm_dir()
        self.assertEqual(path.name, "mylm")
        self.assertEqual(path.parent.name, "learning_workbench")
