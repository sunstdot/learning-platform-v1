import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from mylm import run_part


class RunPartTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.out = Path(self.temp.name)

    def read(self, part):
        return json.loads((self.out / f"{part}.json").read_text(encoding="utf-8"))

    def test_h01_writes_artifact_with_schema(self):
        run_part.run("h01", choice=1, note="先猜按首次出现", out_dir=self.out)
        data = self.read("h01")
        for key in ("part", "at", "ok", "prediction", "checks", "skipped", "note"):
            self.assertIn(key, data)
        self.assertEqual(data["part"], "h01")
        self.assertEqual(data["prediction"]["choice"], 1)

    def test_h01_fails_when_vocab_unimplemented(self):
        run_part.run("h01", out_dir=self.out)
        self.assertFalse(self.read("h01")["ok"])

    def test_skip_requires_note(self):
        with self.assertRaisesRegex(ValueError, "note"):
            run_part.run("h01", skip=True, out_dir=self.out)

    def test_skip_marks_and_does_not_run_checks(self):
        run_part.run("h01", skip=True, note="张量部分我记得，跳过", out_dir=self.out)
        data = self.read("h01")
        self.assertTrue(data["skipped"])
        self.assertFalse(data["ok"])
        self.assertEqual(data["checks"], {"skipped": True})

    def test_unknown_part(self):
        with self.assertRaisesRegex(ValueError, "h99"):
            run_part.run("h99", out_dir=self.out)

    def test_skip_still_rejects_unknown_part(self):
        with self.assertRaisesRegex(ValueError, "h99"):
            run_part.run("h99", skip=True, note="x", out_dir=self.out)

    def test_skip_rejects_part_below_range(self):
        with self.assertRaisesRegex(ValueError, "h00"):
            run_part.run("h00", skip=True, note="x", out_dir=self.out)

    def test_skip_accepts_last_valid_part(self):
        run_part.run("h30", skip=True, note="x", out_dir=self.out)
        data = self.read("h30")
        self.assertTrue(data["skipped"])
        self.assertFalse(data["ok"])

    def test_cli_returns_zero_even_when_checks_fail(self):
        code = run_part.main(["h01"], out_dir=self.out)
        self.assertEqual(code, 0)

    def test_h02_writes_artifact_with_schema(self):
        run_part.run("h02", choice=1, note="先猜按首次出现", out_dir=self.out)
        data = self.read("h02")
        self.assertEqual(set(data), {"part", "at", "ok", "prediction", "checks", "skipped", "note"})
        self.assertEqual(data["part"], "h02")
        self.assertEqual(data["prediction"]["choice"], 1)
        self.assertFalse(data["skipped"])

    def test_h02_fails_closed_on_skeleton(self):
        run_part.run("h02", out_dir=self.out)
        data = self.read("h02")
        self.assertIs(data["ok"], False)
        self.assertIn("reason", data["checks"])
        self.assertIs(data["checks"]["special_tokens"], False)
        self.assertIs(data["checks"]["contiguous"], False)

    def test_h03_writes_artifact_with_schema(self):
        run_part.run("h03", choice=2, note="空串应该返回空表", out_dir=self.out)
        data = self.read("h03")
        self.assertEqual(set(data), {"part", "at", "ok", "prediction", "checks", "skipped", "note"})
        self.assertEqual(data["part"], "h03")
        self.assertEqual(data["prediction"]["choice"], 2)
        self.assertFalse(data["skipped"])

    def test_h03_fails_closed_on_skeleton(self):
        run_part.run("h03", out_dir=self.out)
        data = self.read("h03")
        self.assertIs(data["ok"], False)
        self.assertIs(data["checks"]["roundtrip_ok"], False)
        self.assertIn("reason", data["checks"])

    def test_registered_checks_are_h01_to_h03(self):
        # 页面只承诺 h01–h03 的命令；多注册或少注册这里都会响。
        self.assertEqual(set(run_part.CHECKS), {"h01", "h02", "h03"})

    def test_h02_rejects_partial_vocab_that_still_looks_contiguous(self):
        # 只留一半真实字符，编号照样连续、特殊符号照样在后——旧实现会误判 ok。
        # 两个词表都在测试里直接构造，不依赖学习者 tokenizer 的实现进度。
        partial = {"我": 0, "在": 1, "学": 2, "<unk>": 3, "<eot>": 4}
        full = {"我": 0, "在": 1, "学": 2, "习": 3, "写": 4, "字": 5,
                "<unk>": 6, "<eot>": 7}
        self.assertEqual(sorted(partial.values()), list(range(len(partial))))
        self.assertEqual(sorted(full.values()), list(range(len(full))))

        with mock.patch.object(run_part.tokenizer, "build_vocab", return_value=partial):
            partial_result = run_part._check_h02()
        with mock.patch.object(run_part.tokenizer, "build_vocab", return_value=full):
            full_result = run_part._check_h02()

        self.assertIs(partial_result["ok"], False)
        self.assertIs(partial_result["checks"]["covers_sample"], False)
        # 漏字符的词表仍满足连续与特殊符号在后，正是它危险的地方。
        self.assertIs(partial_result["checks"]["contiguous"], True)
        self.assertIs(partial_result["checks"]["special_tokens"], True)

        self.assertIs(full_result["ok"], True)
        self.assertIs(full_result["checks"]["covers_sample"], True)
        self.assertEqual(full_result["checks"]["vocab_size"], len(set(run_part.SAMPLE_TEXT)) + 2)

    def test_h02_and_h03_reachable_from_cli(self):
        for part in ("h02", "h03"):
            with self.subTest(part=part):
                self.assertEqual(run_part.main([part], out_dir=self.out), 0)
                self.assertFalse(self.read(part)["ok"])
