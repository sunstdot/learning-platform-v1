"""Batch-generate stepDetail for steps that don't have it yet.

Replicates what the frontend does on first step-select: runs
generate_step_detail_stream() and assembles the cached stepDetail object
(main 'result' content + 'learning_radar' merged from the 'radar' event).

- Processes steps sequentially.
- Skips steps that already have a stepDetail with action_steps.
- Writes directly to each step's split cache file, preserving any existing
  aiCache for that step.

Usage:
    python scripts/generate_step_details.py START END        # inclusive range
    python scripts/generate_step_details.py 16 26
    python scripts/generate_step_details.py 8 8 --force      # regenerate even if present
"""
import asyncio
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import routers.cache as cache_mod  # noqa: E402
from routers.books import load_book  # noqa: E402
from services.step_detail import generate_step_detail_stream  # noqa: E402


def load_index():
    with open(cache_mod.PLANS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_step_file(plan_key: str, step_id: str, step_detail, ai_for_step) -> None:
    plan_dir = cache_mod._plan_dir(plan_key)
    os.makedirs(plan_dir, exist_ok=True)
    entry = {"stepDetail": step_detail, "aiCache": ai_for_step}
    with open(os.path.join(plan_dir, f"{step_id}.json"), "w", encoding="utf-8") as f:
        json.dump(entry, f, ensure_ascii=False, indent=2)


async def generate_one(step: dict, book_data: dict, previous_steps: list[dict]) -> dict | None:
    """Run the detail stream and assemble the cached stepDetail object."""
    detail = None
    async for evt in generate_step_detail_stream(
        step,
        book_data,
        detail_level="normal",
        previous_steps=previous_steps,
    ):
        ev, data = evt["event"], evt["data"]
        if ev == "result":
            detail = data
        elif ev == "radar" and detail is not None:
            detail = {**detail, "learning_radar": data}
        elif ev == "error":
            raise RuntimeError(data)
    return detail


def main(start: int, end: int, force: bool):
    index = load_index()
    plan_key = index["activePlanKey"]
    plan = index["plans"][plan_key]
    steps_meta = {s["step_id"]: s for s in plan["steps"]}
    ordered_steps = plan["steps"]
    book_id = plan["bookId"]
    book_data = load_book(book_id)

    print(f"Plan: {plan_key}")
    print(f"Generating stepDetail for steps {start}..{end} (force={force})\n", flush=True)

    done = skipped = failed = 0
    for n in range(start, end + 1):
        step_id = f"step_{n}"
        meta = steps_meta.get(step_id)
        if not meta:
            print(f"[{step_id}] not in plan — skip", flush=True)
            continue

        # Reassemble current cache for this step from its file.
        sdc, ai = cache_mod._read_step_caches(plan_key)
        existing_detail = sdc.get(step_id)
        ai_for_step = ai.get(step_id) or {}

        if existing_detail and existing_detail.get("action_steps") and not force:
            skipped += 1
            print(f"[{step_id}] already has detail ({len(existing_detail['action_steps'])} action steps) — skip", flush=True)
            continue

        title = meta.get("title", step_id)
        print(f"=== {step_id}: {title} — generating detail ===", flush=True)
        t0 = time.time()
        try:
            current_index = ordered_steps.index(meta)
            detail = asyncio.run(generate_one(meta, book_data, ordered_steps[:current_index]))
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"  FAILED: {e}", flush=True)
            continue

        if not detail or not detail.get("action_steps"):
            failed += 1
            print("  FAILED: empty detail / no action_steps", flush=True)
            continue

        save_step_file(plan_key, step_id, detail, ai_for_step)
        done += 1
        print(f"  detail saved ({len(detail['action_steps'])} action steps, {time.time() - t0:.1f}s)\n", flush=True)

    print(f"FINISHED. generated={done} skipped={skipped} failed={failed}", flush=True)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    force = "--force" in sys.argv
    start = int(args[0]) if args else 16
    end = int(args[1]) if len(args) > 1 else 26
    main(start, end, force)
