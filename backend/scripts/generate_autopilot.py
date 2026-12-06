"""Batch-generate AutoPilot 模式 explanations for a range of steps.

For each step it generates an "AI 详细讲解" for every action_step (逐步操作),
exactly replicating what the frontend AutoPilot panel sends to /api/chat.

- Processes steps strictly sequentially (steps may have prerequisite dependencies).
- Within a step, action_steps are processed in order, with cumulative
  previous-step context (same as the UI).
- Skips any explanation already present in the cache.
- Saves incrementally to each step's split cache file, so progress survives
  interruption.

Usage:
    python scripts/generate_autopilot.py [START] [END]      # default 1 8
"""
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import routers.cache as cache_mod  # noqa: E402
from services.llm_client import chat  # noqa: E402


def build_system_prompt(
    step_title: str,
    step_objective: str,
    chapter_refs: list[str] | None = None,
    prior_steps: list[dict] | None = None,
) -> str:
    context = ""
    if step_title:
        context = f"当前学习步骤：{step_title}\n"
    if step_objective:
        context += f"步骤目标：{step_objective}\n"
    if chapter_refs:
        context += f"原书对应章节：{'、'.join(chapter_refs)}\n"
    if prior_steps:
        prior_lines = [
            f"- {s.get('step_id', '')}: {s.get('title', '')}"
            + (f"（已产出：{s['deliverable']}）" if s.get("deliverable") else "")
            for s in prior_steps[-8:]
        ]
        context += (
            "学习者此前已完成的前序步骤（禁止重抄这些模块的代码或从零解释它们）：\n"
            + "\n".join(prior_lines)
            + "\n"
        )
    system_prompt = (
        "你是一个面向非科班学习者的 AI 导师，帮助用户用最短时间吃透核心概念、干中学。"
        "核心原则：1) 延续统一的「文字接龙工厂流水线」心智模型，不每步换无关比喻；"
        "2) 聚焦增量：前序步骤已经实现的模块（如分词器、DataLoader、GPTModel、交叉熵损失）不要重抄代码或重讲定义，用括号一句话提醒即可；"
        "3) 遇到新专业词先用括号写一句大白话，再给 2-3 个数字的极小手算例子，最后给只包含本步新增逻辑的精简代码（10-30行）和中文注释；"
        "4) 主动点明这里对应原书哪一节，告诉学习者先看哪段最划算。"
        "用中文回答。"
    )
    if context:
        system_prompt += f"\n\n当前上下文：\n{context}"
    return system_prompt


def build_user_prompt(action_steps: list, idx: int, knowledge_map: list | None = None) -> str:
    previous_context = ""
    if idx > 0:
        prev_list = "\n".join(
            f"步骤{i + 1}：{s.get('action', '')}"
            + (f" — {s['detail']}" if s.get("detail") else "")
            for i, s in enumerate(action_steps[:idx])
        )
        previous_context = (
            "学生在本大步中已经按顺序完成了以下子步骤：\n"
            f"{prev_list}\n\n"
            "去重硬性规则：\n"
            "- 禁止重复上面子步骤或前序大步已讲过的概念与代码，涉及时只用括号一句话带过（如：`GPTModel` 前面已建好，这里直接 `import` 调用）\n"
            "- **严禁**再贴一遍完整的 `LayerNorm / MultiHeadAttention / TransformerBlock / GPTModel / DataLoader` 定义\n"
            "- 重点只写这一小步**真正新增的 10-30 行代码和 1 个新直觉**\n\n"
        )

    step = action_steps[idx]
    action = step.get("action", "")
    if step.get("detail"):
        action = f"{action}: {step['detail']}"

    km_hint = ""
    related_ids = step.get("related_knowledge") or []
    if knowledge_map and related_ids:
        km_by_id = {k.get("id"): k for k in knowledge_map if k.get("id")}
        matched_km = [km_by_id[kid] for kid in related_ids if kid in km_by_id]
        if matched_km:
            km_lines = [
                f"- {k.get('name', '')}（原书参考：{k.get('book_ref', '无')}）：{k.get('quick_explain', '')}"
                for k in matched_km
            ]
            km_hint = "本小步关联知识点与原书位置：\n" + "\n".join(km_lines) + "\n\n"

    book_tip = f"\n原书位置提示：{step['book_tip']}" if step.get("book_tip") else ""

    return (
        f"{previous_context}{km_hint}"
        "请按**增量微课**结构解释这个操作子步骤（总篇幅精简高密度，控制在 800-1500 字内，拒绝注水和重复样板）：\n\n"
        "### 1. 这小步新增了什么（1-2句话）\n"
        "直接说清本步在「文字接龙工厂流水线」里新加了哪个零件，如果删掉它会出什么问题。\n\n"
        "### 2. 通俗直觉 + 极小数字例子\n"
        "只讲本步**首次出现**的新概念（专业词后用括号附一句人话），并用 2-3 个数字手算一遍输入→输出变化。\n\n"
        "### 3. 本步增量代码（仅展示新增/修改的 10-30 行，带中文注释）\n"
        "假设前序模块均已存在并可直接导入，不要粘贴前序步骤的整套类定义。\n\n"
        "### 4. 原书翻页指引\n"
        "一句话告诉学习者：对应原书哪一节/哪个 Listing，现在先看哪几段最有用。\n\n"
        f"操作步骤：\n{action}{book_tip}"
    )


def save_step_file(plan_key: str, step_id: str, step_detail, ai_for_step) -> None:
    plan_dir = cache_mod._plan_dir(plan_key)
    os.makedirs(plan_dir, exist_ok=True)
    entry = {"stepDetail": step_detail, "aiCache": ai_for_step}
    path = os.path.join(plan_dir, f"{step_id}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(entry, f, ensure_ascii=False, indent=2)


def load_full():
    if not os.path.isfile(cache_mod.PLANS_FILE):
        raise SystemExit("plans.json not found")
    with open(cache_mod.PLANS_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data


def main(start: int, end: int, force: bool = False, workers: int = 5):
    index = load_full()
    plan_key = index.get("activePlanKey")
    if not plan_key or plan_key not in index.get("plans", {}):
        raise SystemExit("no active plan in cache")
    plan = index["plans"][plan_key]
    all_steps = plan.get("steps", [])
    steps_meta = {s["step_id"]: s for s in all_steps}
    step_order = {s["step_id"]: i for i, s in enumerate(all_steps)}

    print(f"Plan: {plan_key}")
    print(f"Generating AutoPilot for steps {start}..{end} (force={force}, workers={workers})\n", flush=True)

    grand_done = grand_skipped = grand_failed = 0
    file_lock = threading.Lock()

    # Build flat list of pending sub-step tasks across the step range
    step_states = {}
    tasks = []
    sdc_all, ai_all = cache_mod._read_step_caches(plan_key)

    for n in range(start, end + 1):
        step_id = f"step_{n}"
        meta = steps_meta.get(step_id, {})
        title = meta.get("title", step_id)
        objective = meta.get("objective", "")
        chapter_refs = meta.get("chapter_refs") or []
        prior_steps = all_steps[: step_order.get(step_id, 0)]

        step_detail = sdc_all.get(step_id)
        if not step_detail or not step_detail.get("action_steps"):
            print(f"[{step_id}] no stepDetail/action_steps — skip step", flush=True)
            continue

        action_steps = step_detail["action_steps"]
        knowledge_map = step_detail.get("knowledge_map") or []
        ai_for_step = dict(ai_all.get(step_id) or {})
        autopilot = {} if force else dict(ai_for_step.get("autopilot") or {})
        if force:
            ai_for_step["autopilot"] = autopilot
            ai_for_step["autopilotIdx"] = 0
            save_step_file(plan_key, step_id, step_detail, ai_for_step)

        system_prompt = build_system_prompt(
            title,
            objective,
            chapter_refs=chapter_refs,
            prior_steps=prior_steps,
        )
        step_states[step_id] = {
            "step_detail": step_detail,
            "ai_for_step": ai_for_step,
            "autopilot": autopilot,
            "total": len(action_steps),
        }

        for idx in range(len(action_steps)):
            key = str(idx)
            existing = autopilot.get(key)
            if existing and not str(existing).startswith("加载失败"):
                grand_skipped += 1
                continue
            user_prompt = build_user_prompt(action_steps, idx, knowledge_map=knowledge_map)
            tasks.append((step_id, idx, len(action_steps), system_prompt, user_prompt))

    print(f"Queued {len(tasks)} sub-steps (skipped {grand_skipped} cached)\n", flush=True)

    def run_task(task):
        step_id, idx, total, system_prompt, user_prompt = task
        t0 = time.time()
        answer = chat(
            messages=[{"role": "user", "content": user_prompt}],
            system_prompt=system_prompt,
        )
        return step_id, idx, total, answer, time.time() - t0

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        future_map = {pool.submit(run_task, t): t for t in tasks}
        for fut in as_completed(future_map):
            step_id, idx, total, _, _ = future_map[fut]
            try:
                _, _, _, answer, elapsed = fut.result()
            except Exception as e:  # noqa: BLE001
                grand_failed += 1
                print(f"  [{step_id} {idx + 1}/{total}] FAILED: {e}", flush=True)
                continue

            with file_lock:
                st = step_states[step_id]
                st["autopilot"][str(idx)] = answer
                st["ai_for_step"]["autopilot"] = st["autopilot"]
                st["ai_for_step"].setdefault("autopilotIdx", 0)
                st["ai_for_step"]["mode"] = "autopilot"
                save_step_file(plan_key, step_id, st["step_detail"], st["ai_for_step"])
                grand_done += 1

            print(
                f"  [{step_id} {idx + 1}/{total}] generated ({len(answer)} chars, {elapsed:.1f}s)",
                flush=True,
            )

    print(
        f"\nFINISHED. generated={grand_done} skipped={grand_skipped} failed={grand_failed}",
        flush=True,
    )


if __name__ == "__main__":
    raw_args = sys.argv[1:]
    force = "--force" in raw_args
    workers = 5
    pos_args = []
    i = 0
    while i < len(raw_args):
        if raw_args[i] == "--workers" and i + 1 < len(raw_args):
            workers = int(raw_args[i + 1])
            i += 2
            continue
        if not raw_args[i].startswith("--"):
            pos_args.append(raw_args[i])
        i += 1

    start = int(pos_args[0]) if pos_args else 1
    end = int(pos_args[1]) if len(pos_args) > 1 else 8
    main(start, end, force=force, workers=workers)
