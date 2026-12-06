"""Batch-generate stepDetail for a range of steps.

- Preserves existing `learning_radar` when already populated (pass `--regen-radar`
  to refresh radar via web search too).
- Processes steps concurrently using `--workers N` (default 4).
- Writes directly to each step's split cache file, preserving any existing
  `aiCache` for that step.

Usage:
    python scripts/generate_step_details.py START END
    python scripts/generate_step_details.py 18 26 --force --workers 4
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


async def generate_one(
    step: dict,
    book_data: dict,
    prior_steps: list[dict] | None = None,
    include_radar: bool = True,
) -> dict | None:
    """Run the detail stream and assemble the cached stepDetail object."""
    detail = None
    async for evt in generate_step_detail_stream(
        step,
        book_data,
        detail_level="normal",
        prior_steps=prior_steps,
        include_radar=include_radar,
    ):
        ev, data = evt["event"], evt["data"]
        if ev == "result":
            detail = data
        elif ev == "radar" and detail is not None:
            detail = {**detail, "learning_radar": data}
        elif ev == "error":
            raise RuntimeError(data)
    return detail


async def run_batch(
    start: int,
    end: int,
    force: bool = False,
    regen_radar: bool = False,
    workers: int = 4,
):
    index = load_index()
    plan_key = index["activePlanKey"]
    plan = index["plans"][plan_key]
    all_steps = plan["steps"]
    steps_meta = {s["step_id"]: s for s in all_steps}
    step_order = {s["step_id"]: i for i, s in enumerate(all_steps)}
    book_id = plan["bookId"]
    book_data = load_book(book_id)

    print(f"Plan: {plan_key}")
    print(
        f"Generating stepDetail for steps {start}..{end} "
        f"(force={force}, regen_radar={regen_radar}, workers={workers})\n",
        flush=True,
    )

    sdc_all, ai_all = cache_mod._read_step_caches(plan_key)
    sem = asyncio.Semaphore(max(1, workers))
    stats = {"done": 0, "skipped": 0, "failed": 0}

    async def process_step(n: int):
        step_id = f"step_{n}"
        meta = steps_meta.get(step_id)
        if not meta:
            print(f"[{step_id}] not in plan — skip", flush=True)
            return

        existing_detail = sdc_all.get(step_id) or {}
        ai_for_step = ai_all.get(step_id) or {}

        if existing_detail.get("action_steps") and not force:
            stats["skipped"] += 1
            print(
                f"[{step_id}] already has detail ({len(existing_detail['action_steps'])} action steps) — skip",
                flush=True,
            )
            return

        existing_radar = existing_detail.get("learning_radar") or {}
        has_radar = bool(existing_radar.get("experts") or existing_radar.get("readings"))
        need_radar = regen_radar or not has_radar

        idx_in_plan = step_order.get(step_id, 0)
        prior_steps = all_steps[:idx_in_plan]
        title = meta.get("title", step_id)

        async with sem:
            print(f"=== {step_id}: {title} (radar={'regen' if need_radar else 'preserve'}) ===", flush=True)
            t0 = time.time()
            try:
                detail = await generate_one(
                    meta,
                    book_data,
                    prior_steps=prior_steps,
                    include_radar=need_radar,
                )
            except Exception as e:  # noqa: BLE001
                stats["failed"] += 1
                print(f"[{step_id}] FAILED: {e}", flush=True)
                return

            if not detail or not detail.get("action_steps"):
                stats["failed"] += 1
                print(f"[{step_id}] FAILED: empty detail / no action_steps", flush=True)
                return

            if not need_radar and existing_radar:
                detail["learning_radar"] = existing_radar

            save_step_file(plan_key, step_id, detail, ai_for_step)
            stats["done"] += 1
            print(
                f"[{step_id}] saved ({len(detail['action_steps'])} actions, "
                f"{len(detail.get('visual_todos', []))} visuals, {time.time() - t0:.1f}s)",
                flush=True,
            )

    await asyncio.gather(*(process_step(n) for n in range(start, end + 1)))
    print(
        f"\nFINISHED. generated={stats['done']} skipped={stats['skipped']} failed={stats['failed']}",
        flush=True,
    )


if __name__ == "__main__":
    raw_args = sys.argv[1:]
    force = "--force" in raw_args
    regen_radar = "--regen-radar" in raw_args
    workers = 4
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

    start = int(pos_args[0]) if pos_args else 16
    end = int(pos_args[1]) if len(pos_args) > 1 else 26
    asyncio.run(run_batch(start, end, force=force, regen_radar=regen_radar, workers=workers))
