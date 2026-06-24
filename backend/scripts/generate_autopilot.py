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
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import routers.cache as cache_mod  # noqa: E402
from services.llm_client import chat  # noqa: E402


def build_system_prompt(step_title: str, step_objective: str) -> str:
    context = ""
    if step_title:
        context = f"当前学习步骤：{step_title}\n"
    if step_objective:
        context += f"步骤目标：{step_objective}\n"
    system_prompt = (
        "你是一个学习助手，帮助用户理解学习过程中遇到的知识点和概念。"
        "默认面向零基础或跨专业学习者回答：先用生活化类比和白话解释核心思想，"
        "再逐步引入专业术语、公式和代码。"
        "遇到矩阵、张量、softmax、mask、Q/K/V、梯度等专业词，必须先用括号解释它的直观含义。"
        "如果涉及代码，给出可运行的最小示例，并用中文注释说明关键行。"
        "回答要准确、易懂，避免一上来堆公式。"
        "用中文回答。"
    )
    if context:
        system_prompt += f"\n\n当前上下文：\n{context}"
    return system_prompt


def build_user_prompt(action_steps: list, idx: int) -> str:
    previous_context = ""
    if idx > 0:
        prev_list = "\n".join(
            f"步骤{i + 1}：{s.get('action', '')}"
            + (f" — {s['detail']}" if s.get("detail") else "")
            for i, s in enumerate(action_steps[:idx])
        )
        previous_context = (
            "学生已经按顺序完成了以下步骤，这些概念不需要从头解释：\n"
            f"{prev_list}\n\n"
            "讲解规则（重要）：\n"
            '- 涉及上面已学的概念时，用一句话简短提醒（例如："Q/K/V 你已经熟悉了，这里的区别是..."），然后直接进入新内容\n'
            "- 某个概念是这步首次出现的新知识，就完整展开，不因为追求简洁而省略\n"
            '- 重点始终放在"这步新增了什么，为什么要这样做"\n\n'
        )

    step = action_steps[idx]
    action = step.get("action", "")
    if step.get("detail"):
        action = f"{action}: {step['detail']}"

    return (
        f"{previous_context}请详细解释这个操作步骤，并且一定要适合零基础学习者阅读。\n\n"
        "请按下面结构回答：\n"
        "1. 先用一个生活化类比解释核心思想，不要一上来写公式。\n"
        "2. 用最少的专业词，把这一步到底要做什么讲清楚。\n"
        "3. 再把类比和专业术语一一对应起来。\n"
        "4. 给出一个很小的数字例子，逐步算出结果。\n"
        "5. 最后给出可运行代码，并用中文注释解释每一行。\n\n"
        "写作要求：\n"
        "- 遇到专业词，先用括号解释它是什么意思。\n"
        "- 公式可以出现，但必须放在通俗解释之后。\n"
        "- 不要假设我已经懂矩阵、softmax、mask、Q/K/V。\n"
        "- 输出要像老师在白板上一边画图一边讲，而不是论文说明。\n\n"
        "操作步骤：\n"
        f"{action}"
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


def main(start: int, end: int):
    index = load_full()
    plan_key = index.get("activePlanKey")
    if not plan_key or plan_key not in index.get("plans", {}):
        raise SystemExit("no active plan in cache")
    plan = index["plans"][plan_key]
    steps_meta = {s["step_id"]: s for s in plan.get("steps", [])}

    print(f"Plan: {plan_key}")
    print(f"Generating AutoPilot for steps {start}..{end}\n", flush=True)

    grand_done = grand_skipped = grand_failed = 0

    for n in range(start, end + 1):
        step_id = f"step_{n}"
        meta = steps_meta.get(step_id, {})
        title = meta.get("title", step_id)
        objective = meta.get("objective", "")

        # Reassemble this step's existing cache from its split file.
        sdc, ai = cache_mod._read_step_caches(plan_key)
        step_detail = sdc.get(step_id)
        if not step_detail or not step_detail.get("action_steps"):
            print(f"[{step_id}] no stepDetail/action_steps — skip step\n", flush=True)
            continue

        action_steps = step_detail["action_steps"]
        ai_for_step = ai.get(step_id) or {}
        autopilot = dict(ai_for_step.get("autopilot") or {})

        system_prompt = build_system_prompt(title, objective)
        print(f"=== {step_id}: {title} ({len(action_steps)} action steps) ===", flush=True)

        for idx in range(len(action_steps)):
            key = str(idx)
            existing = autopilot.get(key)
            if existing and not str(existing).startswith("加载失败"):
                grand_skipped += 1
                print(f"  [{idx + 1}/{len(action_steps)}] cached, skip", flush=True)
                continue

            user_prompt = build_user_prompt(action_steps, idx)
            t0 = time.time()
            try:
                answer = chat(
                    messages=[{"role": "user", "content": user_prompt}],
                    system_prompt=system_prompt,
                )
            except Exception as e:  # noqa: BLE001
                grand_failed += 1
                print(f"  [{idx + 1}/{len(action_steps)}] FAILED: {e}", flush=True)
                continue

            autopilot[key] = answer
            grand_done += 1

            # Persist after every explanation.
            ai_for_step["autopilot"] = autopilot
            ai_for_step.setdefault("autopilotIdx", 0)
            ai_for_step["mode"] = "autopilot"
            save_step_file(plan_key, step_id, step_detail, ai_for_step)

            print(
                f"  [{idx + 1}/{len(action_steps)}] generated "
                f"({len(answer)} chars, {time.time() - t0:.1f}s)",
                flush=True,
            )

        print(f"--- {step_id} done ---\n", flush=True)

    print(
        f"FINISHED. generated={grand_done} skipped={grand_skipped} failed={grand_failed}",
        flush=True,
    )


if __name__ == "__main__":
    start = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    end = int(sys.argv[2]) if len(sys.argv) > 2 else 8
    main(start, end)
