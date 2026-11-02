"""可视化与 TODO 的枚举和校验。

本阶段生成端不产出 visual，全部写 todo；VISUAL_KINDS 保留给人工补齐时校验。
"""
VISUAL_KINDS: dict[str, set[str]] = {
    "shape_transform": {"shapes"},      # tensor / model / heads
    "data_flow": {"stages"},            # pipeline / window
    "state_compare": {"steps"},         # training / debugging / checkpoint
    "param_sweep": {"param", "range"},  # optimization / sampling
    "sequence_step": {"sequence"},      # attention / instruction
    "curve": {"series"},                # evaluation / lossAverage
    "metrics": {"labels"},              # classificationMetrics
    "tokens": {"text"},                 # Tokenization
}

# interactive: 手动点击/拖拽；video: 视频；diagram: 静态图解；animation: 自动播放动画
TODO_FORMS = {"interactive", "video", "diagram", "animation"}


def validate_visual(visual: dict) -> list[str]:
    kind = (visual or {}).get("kind")
    if kind not in VISUAL_KINDS:
        return [f"未知的 visual.kind: {kind!r}"]
    params = (visual or {}).get("params") or {}
    if not isinstance(params, dict):
        return ["visual.params 必须是对象"]
    missing = VISUAL_KINDS[kind] - set(params)
    if missing:
        return [f"{kind} 缺少参数: {', '.join(sorted(missing))}"]
    return []


def validate_todo(todo: dict) -> list[str]:
    form = (todo or {}).get("form")
    errors: list[str] = []
    if form not in TODO_FORMS:
        errors.append(f"todo.form 必须是 {sorted(TODO_FORMS)} 之一，实际是 {form!r}")
    if not (todo or {}).get("reason", "").strip():
        errors.append("todo.reason 不能为空")
    return errors
