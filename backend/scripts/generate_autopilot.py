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
from prompts.continuous_learning import teaching_system_prompt, action_explanation_prompt


def build_system_prompt(step_title: str, step_objective: str) -> str:
    return teaching_system_prompt() + f"\n当前学习步骤：{step_title}\n步骤目标：{step_objective}"


def build_user_prompt(action_steps: list, idx: int) -> str:
    return action_explanation_prompt(action_steps, idx)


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
    if plan.get("contentVersion") == 3 or plan.get("curriculumVersion") == 2:
        print("各原小节已有优化讲解，不再批量追加重复长文。")
        print("修改课程源后运行 scripts/rebuild_curriculum.py --refresh；个别疑问请在当前段向导师提问。")
        return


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
