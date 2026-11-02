"""每个零件的统一入口：跑检查、写 artifacts/hNN.json。"""
import argparse
import io
import json
import re
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
# 直接从 mylm/ 里运行脚本时，把 learning_workbench 放回 sys.path，
# 这样 `from mylm import tokenizer` 与 `python3 -m mylm.run_part` 都能工作。
if str(HERE.parent) not in sys.path:
    sys.path.insert(0, str(HERE.parent))

from mylm import tokenizer, train  # noqa: E402  （必须在 sys.path 调整之后）

PART_ID = re.compile(r"^h(0[1-9]|[12]\d|30)$")  # 合法零件编号 h01–h30
# 三个零件共用同一段样本文本，各自的检查才对得上；要改就一起改。
SAMPLE_TEXT = "我在学习我在写字"
EMPTY_VOCAB = "build_vocab 返回空词表"


def _check_h01():
    vocab = tokenizer.build_vocab(SAMPLE_TEXT)
    if not vocab:
        return {"ok": False, "checks": {"reason": EMPTY_VOCAB}}
    ids = sorted(vocab.values())
    contiguous = ids == list(range(len(ids)))
    size_ok = len(vocab) - len(set(SAMPLE_TEXT)) == 2
    vocab_entries = [{"token": token, "id": index} for token, index in sorted(
        vocab.items(), key=lambda item: item[1]) if token not in (tokenizer.UNK, tokenizer.EOT)]
    return {"ok": contiguous and size_ok,
            "checks": {"contiguous": contiguous, "special_added": size_ok,
                       "vocab_size": len(vocab), "vocab_entries": vocab_entries}}


def _check_h02():
    vocab = tokenizer.build_vocab(SAMPLE_TEXT)
    if not vocab:
        return {"ok": False, "checks": {"special_tokens": False, "contiguous": False,
                                       "covers_sample": False, "vocab_size": 0,
                                       "reason": EMPTY_VOCAB}}
    ids = sorted(vocab.values())
    contiguous = ids == list(range(len(ids)))
    real_ids = [vocab[c] for c in set(SAMPLE_TEXT) if c in vocab]
    special_ids = [vocab.get(tokenizer.UNK), vocab.get(tokenizer.EOT)]
    # 先确认两个特殊符号都在，再比较编号，避免 None 参与大小比较。
    special_tokens = (all(i is not None for i in special_ids)
                      and bool(real_ids)
                      and all(i > max(real_ids) for i in special_ids))
    # 光有连续编号和「特殊符号在后」还不够：漏掉一半真实字符的词表同样满足
    # 这两条。必须核对样本里每个字符都在词表里。这一条只保证词表「至少」覆盖
    # 样本；「不多不少、恰好原大小 + 2」的等号判定在 h01 的 size_ok 里。
    covers_sample = set(SAMPLE_TEXT) <= set(vocab)
    return {"ok": contiguous and special_tokens and covers_sample,
            "checks": {"special_tokens": special_tokens, "contiguous": contiguous,
                       "covers_sample": covers_sample, "vocab_size": len(vocab),
                       "special_ids": {tokenizer.UNK: vocab.get(tokenizer.UNK),
                                       tokenizer.EOT: vocab.get(tokenizer.EOT)}}}


def _check_h03():
    vocab = tokenizer.build_vocab(SAMPLE_TEXT)
    tok = tokenizer.Tokenizer(vocab)
    encoded = tok.encode(SAMPLE_TEXT)
    decoded = tok.decode(encoded)
    roundtrip_ok = decoded == SAMPLE_TEXT
    empty_ok = tok.encode("") == [] and tok.decode([]) == ""
    checks = {"roundtrip_ok": roundtrip_ok, "empty_ok": empty_ok,
              "sample_text": SAMPLE_TEXT, "encoded": encoded, "decoded": decoded}
    if not vocab:
        checks["reason"] = EMPTY_VOCAB
    return {"ok": roundtrip_ok and empty_ok, "checks": checks}


# h04 与 h05 的判据是同一条：tokenizer 的测试套件全部通过。命令不能再写成
# `python3 -m unittest`——那条命令不写产物，页面就无法知道这一件过了没有。
TOKENIZER_SUITE = "mylm.test_tokenizer"


def _run_tokenizer_suite():
    """在进程内跑 tokenizer 的测试套件，返回 (是否全部通过, 计数)。

    收集阶段就 import 失败时，loadTestsFromName 返回的是一个必失败的用例，
    跑起来记作 error；连收集都抛异常时这里显式判失败——两种情况都不会被
    当成「通过」，骨架没填完就一定是 ok=false。
    """
    try:
        suite = unittest.defaultTestLoader.loadTestsFromName(TOKENIZER_SUITE)
        result = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)
    except Exception as exc:
        return False, {"tests_run": 0, "failures": 0, "errors": 1,
                       "reason": f"{type(exc).__name__}: {exc}"}
    # 一个用例都没收集到不算通过：空套件不该让零件变绿。
    passed = result.testsRun > 0 and result.wasSuccessful()
    return passed, {"tests_run": result.testsRun,
                    "failures": len(result.failures),
                    "errors": len(result.errors)}


def _check_h04():
    ok, checks = _run_tokenizer_suite()
    return {"ok": ok, "checks": checks}


def _check_h05():
    # 检查点不加新判据：重写的 tokenizer.py 要能过同一套用例。
    ok, checks = _run_tokenizer_suite()
    return {"ok": ok, "checks": checks}


# 已完成的零件在这里注册；其余零件仍可显式 --skip。
CHECKS = {"h01": _check_h01, "h02": _check_h02, "h03": _check_h03,
          "h04": _check_h04, "h05": _check_h05, "h22": train.run_training_demo}


def run(part_id, choice=None, note="", skip=False, out_dir=None):
    if skip:
        # 跳过的零件还没有检查函数，只要求编号形状合法
        if not PART_ID.match(part_id):
            raise ValueError(f"没有 {part_id} 这一件（零件编号是 h01–h30）")
        if not note.strip():
            raise ValueError("跳过必须写 note 说明原因")
    elif part_id not in CHECKS:
        raise ValueError(f"没有 {part_id} 的检查（未实现的零件请用 --skip）")
    out = Path(out_dir) if out_dir else HERE / "artifacts"
    out.mkdir(parents=True, exist_ok=True)
    if skip:
        result = {"ok": False, "checks": {"skipped": True}}
    else:
        try:
            result = CHECKS[part_id]()
        except NotImplementedError as exc:
            result = {"ok": False, "checks": {"reason": f"未实现：{exc}"}}
        except Exception as exc:  # 骨架里的空实现可能抛出任何形状错误
            result = {"ok": False, "checks": {"reason": f"{type(exc).__name__}: {exc}"}}
    artifact = {
        "part": part_id,
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "ok": bool(result["ok"]),
        "prediction": {"choice": choice, "reason": note} if choice is not None else None,
        "checks": result["checks"],
        "skipped": bool(skip),
        "note": note,
    }
    (out / f"{part_id}.json").write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    return artifact


def main(argv=None, out_dir=None):
    parser = argparse.ArgumentParser(description="运行一个零件并写入产物")
    parser.add_argument("part")
    parser.add_argument("--choice", type=int)
    parser.add_argument("--note", default="")
    parser.add_argument("--skip", action="store_true")
    args = parser.parse_args(argv)
    try:
        artifact = run(args.part, args.choice, args.note, args.skip, out_dir)
    except ValueError as exc:
        print(f"参数错误：{exc}")
        return 2
    print(json.dumps(artifact, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
