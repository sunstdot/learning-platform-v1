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
        # 直接钉住「骨架期」的形态：词表为空时 h01 必须 ok=false。
        # 用 mock 固定骨架行为，学习者填完 tokenizer 后这条不会转红。
        with mock.patch.object(run_part.tokenizer, "build_vocab", return_value={}):
            run_part.run("h01", out_dir=self.out)
        data = self.read("h01")
        self.assertIs(data["ok"], False)
        self.assertIn("reason", data["checks"])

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
        with mock.patch.object(run_part.tokenizer, "build_vocab", return_value={}):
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
        # 三条一起钉成骨架行为：只 patch build_vocab 的话，空词表下仍会调用
        # 学习者写的 encode/decode。正确答案里若直接读 self.vocab[UNK]（没用缓存的
        # self.unk），空词表就抛 KeyError，run() 兜成 {reason:...}，产物里没有
        # roundtrip_ok，这条测试反而会红——那是实现风格差异，不是缺陷。
        with mock.patch.object(run_part.tokenizer, "build_vocab", return_value={}), \
                mock.patch.object(run_part.tokenizer.Tokenizer, "encode", return_value=[]), \
                mock.patch.object(run_part.tokenizer.Tokenizer, "decode", return_value=""):
            run_part.run("h03", out_dir=self.out)
        data = self.read("h03")
        self.assertIs(data["ok"], False)
        self.assertIs(data["checks"]["roundtrip_ok"], False)
        self.assertIs(data["checks"]["empty_ok"], True)
        self.assertIn("reason", data["checks"])

    def test_tokenizer_suite_name_is_pinned(self):
        # 所有 h04/h05 用例都截获了 loadTestsFromName，套件名写错也没人察觉，
        # 学习者那边却会静默失败。这里把名字本身钉住。
        self.assertEqual(run_part.TOKENIZER_SUITE, "mylm.test_tokenizer")

    def test_tokenizer_suite_name_actually_loads(self):
        # 名字对还不够：得真能收集出用例。只数个数，不看通过与否，
        # 所以与学习者填到哪一步无关。
        suite = unittest.defaultTestLoader.loadTestsFromName(run_part.TOKENIZER_SUITE)
        self.assertGreater(suite.countTestCases(), 0)

    def test_m1_artifacts_include_real_learning_evidence(self):
        full = {"我": 0, "在": 1, "学": 2, "习": 3, "写": 4, "字": 5,
                "<unk>": 6, "<eot>": 7}
        with mock.patch.object(run_part.tokenizer, "build_vocab", return_value=full):
            h01 = run_part._check_h01()
            h02 = run_part._check_h02()
        self.assertEqual(h01["checks"]["vocab_entries"], [
            {"token": "我", "id": 0}, {"token": "在", "id": 1},
            {"token": "学", "id": 2}, {"token": "习", "id": 3},
            {"token": "写", "id": 4}, {"token": "字", "id": 5},
        ])
        self.assertEqual(h02["checks"]["special_ids"], {"<unk>": 6, "<eot>": 7})

        with mock.patch.object(run_part.tokenizer, "build_vocab", return_value=full), \
                mock.patch.object(run_part.tokenizer.Tokenizer, "encode", return_value=[0, 1, 2]), \
                mock.patch.object(run_part.tokenizer.Tokenizer, "decode", return_value="我在学"):
            h03 = run_part._check_h03()
        self.assertEqual(h03["checks"]["sample_text"], run_part.SAMPLE_TEXT)
        self.assertEqual(h03["checks"]["encoded"], [0, 1, 2])
        self.assertEqual(h03["checks"]["decoded"], "我在学")

    def test_registered_checks_are_m1_and_h22(self):
        self.assertEqual(set(run_part.CHECKS), {"h01", "h02", "h03", "h04", "h05", "h22"})

    def test_h22_writes_prediction_into_artifact(self):
        run_part.run("h22", choice=0, note="backward 只算梯度", out_dir=self.out)
        data = self.read("h22")
        self.assertEqual(data["prediction"], {"choice": 0, "reason": "backward 只算梯度"})
        self.assertEqual(data["part"], "h22")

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
        # 只钉「命令行跑得通、产物形状对」。ok 取决于学习者 tokenizer 的进度，
        # 在这里断言它，等学习者填完实现这条测试就会转红。
        for part in ("h02", "h03"):
            with self.subTest(part=part):
                self.assertEqual(run_part.main([part], out_dir=self.out), 0)
                data = self.read(part)
                self.assertEqual(set(data), {"part", "at", "ok", "prediction",
                                             "checks", "skipped", "note"})
                self.assertEqual(data["part"], part)

    def test_h04_and_h05_write_artifacts_with_schema(self):
        run_part.run("h04", choice=1, note="未知字符映射到 unk", out_dir=self.out)
        run_part.run("h05", choice=0, note="重写时先想起词表构建", out_dir=self.out)
        for part, choice in (("h04", 1), ("h05", 0)):
            with self.subTest(part=part):
                data = self.read(part)
                self.assertEqual(set(data), {"part", "at", "ok", "prediction",
                                             "checks", "skipped", "note"})
                self.assertEqual(data["part"], part)
                self.assertEqual(data["prediction"]["choice"], choice)
                self.assertIs(data["skipped"], False)
                self.assertIsInstance(data["ok"], bool)

    def test_h04_and_h05_fail_closed_when_the_suite_is_red(self):
        # 判据的来源是套件结果，不是学习者 tokenizer 的进度：这里换掉加载器，
        # 喂一个必然失败的套件，h04/h05 就必须 ok=false 且计数如实。
        class RedTest(unittest.TestCase):
            def test_red(self):
                self.fail("模拟套件里的失败用例")

        def build_red_suite(*_args, **_kwargs):
            return unittest.TestSuite([RedTest("test_red")])

        with mock.patch.object(run_part.unittest.defaultTestLoader, "loadTestsFromName",
                               side_effect=build_red_suite):
            for part in ("h04", "h05"):
                with self.subTest(part=part):
                    run_part.run(part, out_dir=self.out)
                    data = self.read(part)
                    checks = data["checks"]
                    self.assertIs(data["ok"], False)
                    self.assertGreater(checks["tests_run"], 0)
                    self.assertGreater(checks["failures"] + checks["errors"], 0)

    def test_h04_and_h05_artifact_goes_green_when_the_suite_passes(self):
        # 同一入口的另一半：套件全过时产物里的 ok 必须是 true。没有这一条，
        # 上面的 fail closed 可以靠「永远判红」蒙混过去。
        class GreenTest(unittest.TestCase):
            def test_green(self):
                self.assertTrue(True)

        def build_green_suite(*_args, **_kwargs):
            return unittest.TestSuite([GreenTest("test_green")])

        with mock.patch.object(run_part.unittest.defaultTestLoader, "loadTestsFromName",
                               side_effect=build_green_suite):
            for part in ("h04", "h05"):
                with self.subTest(part=part):
                    run_part.run(part, out_dir=self.out)
                    data = self.read(part)
                    self.assertIs(data["ok"], True)
                    self.assertEqual(data["checks"],
                                     {"tests_run": 1, "failures": 0, "errors": 0})

    def test_h04_and_h05_do_not_swallow_a_broken_import(self):
        # 收集阶段就出错时必须继续 fail closed，而不是把异常吞成 ok。
        with mock.patch.object(run_part.unittest.defaultTestLoader, "loadTestsFromName",
                               side_effect=ImportError("mylm.test_tokenizer 起不来")):
            for part in ("h04", "h05"):
                with self.subTest(part=part):
                    result = run_part.CHECKS[part]()
                    self.assertIs(result["ok"], False)
                    self.assertEqual(set(result["checks"]),
                                     {"tests_run", "failures", "errors", "reason"})
                    self.assertEqual(result["checks"]["errors"], 1)

    def test_h04_and_h05_fail_closed_when_the_suite_collects_nothing(self):
        # 空套件（0 个用例）不该被判成通过。
        with mock.patch.object(run_part.unittest.defaultTestLoader, "loadTestsFromName",
                               return_value=unittest.TestSuite([])):
            for part in ("h04", "h05"):
                with self.subTest(part=part):
                    result = run_part.CHECKS[part]()
                    self.assertIs(result["ok"], False)
                    self.assertEqual(result["checks"]["tests_run"], 0)

    def test_h04_and_h05_can_reach_ok_once_the_suite_passes(self):
        # 用一个必然通过的一次性套件替换加载器，证明「全过 → ok=true」这条路是通的。
        # 每次调用要新造一个 suite：同一个 suite 跑第二遍会被清空。
        class GreenTest(unittest.TestCase):
            def test_green(self):
                self.assertTrue(True)

        def build_green_suite(*_args, **_kwargs):
            return unittest.TestSuite([GreenTest("test_green")])

        with mock.patch.object(run_part.unittest.defaultTestLoader, "loadTestsFromName",
                               side_effect=build_green_suite):
            for part in ("h04", "h05"):
                with self.subTest(part=part):
                    result = run_part.CHECKS[part]()
                    self.assertIs(result["ok"], True)
                    self.assertEqual(result["checks"],
                                     {"tests_run": 1, "failures": 0, "errors": 0})
