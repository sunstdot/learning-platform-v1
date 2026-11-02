"""自顶向下学习台的阶梯定义：载入、校验、概览与单零件详情。"""
import json
from functools import lru_cache
from pathlib import Path

from services.learner_state import read_part_state

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
PARTS_FILE = "ladder/parts.json"
MILESTONES = ["M1", "M2", "M3", "M4", "M5", "M6"]
COMPLETE_PART_IDS = {"h01", "h02", "h03", "h04", "h05", "h22"}
MAX_WRITE_LINES = 20


def part_ids(count=30):
    return [f"h{i:02d}" for i in range(1, count + 1)]


PART_IDS = part_ids()


def load_parts(data_dir=DATA_DIR):
    return json.loads((Path(data_dir) / PARTS_FILE).read_text(encoding="utf-8"))


def validate_parts(parts, refinements):
    """结构、顺序与 refs 的合法性。只读校验，不改数据。"""
    owned = parts.get("parts") or []
    ids = [p.get("id") for p in owned]
    if ids != PART_IDS:
        raise ValueError(f"零件顺序或数量被改变：期望 {PART_IDS[:3]}…共 {len(PART_IDS)} 个")
    for milestone in MILESTONES:
        members = [p for p in owned if p.get("milestone") == milestone]
        if not members:
            raise ValueError(f"{milestone} 没有零件")
        checkpoints = [p for p in members if p.get("checkpoint")]
        if len(checkpoints) != 1 or members[-1]["id"] != checkpoints[0]["id"]:
            raise ValueError(f"{milestone} 必须且只能以检查点收尾")
    for part in owned:
        milestone = part.get("milestone")
        if milestone not in MILESTONES:
            raise ValueError(
                f'{part.get("id")} 的 milestone={milestone} 不在 '
                f'{"、".join(MILESTONES)} 之内')
        refs = part.get("refs") or []
        if not any(ref.get("role") == "core" for ref in refs):
            raise ValueError(f'{part["id"]} 缺少 role=core 的引用')
        if "write_lines" in part and not 0 < part["write_lines"] <= MAX_WRITE_LINES:
            raise ValueError(f'{part["id"]} write_lines 必须在 1–{MAX_WRITE_LINES} 之间')
        for ref in refs:
            step_id, order = ref.get("step_id"), ref.get("action_order")
            actions = (refinements.get(step_id) or {}).get("actions") or []
            if not actions:
                raise ValueError(f'{part["id"]} 引用了不存在的 {step_id}')
            if not any(a.get("order") == order for a in actions):
                raise ValueError(f'{part["id"]} 引用的 {step_id} 没有 action_order={order}')
        if part["id"] in COMPLETE_PART_IDS:
            for key in ("product", "gap", "files", "write_lines", "scaffold",
                        "predict", "run", "compare", "done"):
                if key not in part:
                    raise ValueError(f'{part["id"]} 缺少 {key}')


DEFAULT_STATE = {"status": "todo", "artifact": None, "card": None, "card_meta": {}}


def _state_for(part_id, state):
    # 缺省值每次给新副本：调用方改写返回的 dict 不会污染后续零件的缺省值。
    return (state or {}).get(part_id) or dict(DEFAULT_STATE)


def overview(state=None):
    parts = load_parts()
    state = state if state is not None else read_part_state()
    ordered = parts["parts"]
    # skipped 是学习者主动越过的零件，不再算「当前要做的那个」。
    current = next((p["id"] for p in ordered
                    if _state_for(p["id"], state)["status"] not in ("done", "skipped")), None)
    cards = [{"part": p["id"], "text": _state_for(p["id"], state)["card"]}
             for p in ordered if _state_for(p["id"], state)["card"]]
    return {
        "goal": parts["goal"],
        "album_prompt": parts["album_prompt"],
        "milestones": parts["milestones"],
        "current_part": current,
        "cards": cards[-3:],
        "parts": [
            {"id": p["id"], "title": p.get("title"), "milestone": p.get("milestone"),
             "checkpoint": bool(p.get("checkpoint")),
             "status": _state_for(p["id"], state)["status"],
             "has_card": bool(_state_for(p["id"], state)["card"])}
            for p in ordered
        ],
    }


@lru_cache(maxsize=1)
def _refinements():
    # 这份 322 节的正文有几 MB，每个零件详情都要查它；进程内缓存一次即可。
    return json.loads((Path(DATA_DIR) / "curriculum/llm-course-refinements.json").read_text(encoding="utf-8"))


def part_detail(part_id, state=None):
    parts = load_parts()
    owned = next((p for p in parts["parts"] if p["id"] == part_id), None)
    if owned is None:
        raise ValueError(f"阶梯里没有 {part_id}")
    refinements = _refinements()
    resolved = []
    for ref in owned.get("refs") or []:
        # 数据校验在别处做（validate_parts）；走到这里还查不到，说明数据被改坏了。
        # 这里仍要给出带零件编号的报错，页面回的是 404 而不是 500。
        actions = (refinements.get(ref.get("step_id")) or {}).get("actions") or []
        if not actions:
            raise ValueError(f'{part_id} 引用了不存在的 {ref.get("step_id")}')
        action = next((a for a in actions if a.get("order") == ref.get("action_order")), None)
        if action is None:
            raise ValueError(
                f'{part_id} 引用的 {ref.get("step_id")} 没有 action_order={ref.get("action_order")}')
        if ref["role"] == "core":
            resolved.append({**ref, "action": action["action"], "concise": action["concise"],
                             "expected": action.get("expected"),
                             "illustration": action.get("illustration"),
                             "visualization": action.get("visualization"),
                             "source_refs": action.get("source_refs") or []})
        else:
            first = (action.get("source_refs") or [{}])[0]
            resolved.append({**ref, "action": action["action"],
                             "url": first.get("url", ""), "title": first.get("title", "")})
    return {**owned, "refs": resolved, "status": _state_for(part_id, state)["status"],
            "artifact": _state_for(part_id, state)["artifact"],
            "card": _state_for(part_id, state)["card"]}
