"""每个零件的统一入口：跑检查、写 artifacts/hNN.json。"""
import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
# 直接从 mylm/ 里运行脚本时，把 learning_workbench 放回 sys.path，
# 这样 `from mylm import tokenizer` 与 `python3 -m mylm.run_part` 都能工作。
if str(HERE.parent) not in sys.path:
    sys.path.insert(0, str(HERE.parent))

from mylm import tokenizer  # noqa: E402  （必须在 sys.path 调整之后）

PART_ID = re.compile(r"^h(0[1-9]|[12]\d|30)$")  # 合法零件编号 h01–h30
CHECKS = {}  # 由 milestones 模块注册


def _check_h01():
    vocab = tokenizer.build_vocab("我在学习我在写字")
    if not vocab:
        return {"ok": False, "checks": {"reason": "build_vocab 返回空词表"}}
    ids = sorted(vocab.values())
    contiguous = ids == list(range(len(ids)))
    size_ok = len(vocab) - len(set("我在学习写字")) == 2
    return {"ok": contiguous and size_ok,
            "checks": {"contiguous": contiguous, "special_added": size_ok, "vocab_size": len(vocab)}}


CHECKS["h01"] = _check_h01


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
