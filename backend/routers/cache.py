import hashlib
import json
import os
import re
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Any

router = APIRouter()

CACHE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "cache")
STEPS_DIR = os.path.join(CACHE_DIR, "steps")
os.makedirs(STEPS_DIR, exist_ok=True)

PLANS_FILE = os.path.join(CACHE_DIR, "plans.json")

# Heavy, per-step fields that are stored in their own files instead of plans.json
HEAVY_FIELDS = ("stepDetailCache", "aiCache")


class SaveCacheRequest(BaseModel):
    plans: dict[str, Any]
    activePlanKey: str | None = None


# --- Plan key <-> directory helpers ---

def _plan_dir_name(plan_key: str) -> str:
    """Map a plan key to a filesystem-safe, collision-free directory name.

    Keeps a readable slug for humans and appends a short hash of the full key
    so distinct keys never collide even after sanitisation.
    """
    slug = re.sub(r"[^\w一-鿿-]", "_", plan_key).strip("_")[:60]
    digest = hashlib.md5(plan_key.encode("utf-8")).hexdigest()[:8]
    return f"{slug}-{digest}" if slug else digest


def _plan_dir(plan_key: str) -> str:
    return os.path.join(STEPS_DIR, _plan_dir_name(plan_key))


# --- Read / write per-step files ---

def _read_step_caches(plan_key: str) -> tuple[dict, dict]:
    """Reassemble {stepDetailCache, aiCache} for a plan from its per-step files."""
    plan_dir = _plan_dir(plan_key)
    step_detail_cache: dict[str, Any] = {}
    ai_cache: dict[str, Any] = {}
    if not os.path.isdir(plan_dir):
        return step_detail_cache, ai_cache
    for fname in os.listdir(plan_dir):
        if not fname.endswith(".json"):
            continue
        step_id = fname[: -len(".json")]
        try:
            with open(os.path.join(plan_dir, fname), "r", encoding="utf-8") as f:
                entry = json.load(f)
        except (json.JSONDecodeError, OSError):
            continue
        if entry.get("stepDetail") is not None:
            step_detail_cache[step_id] = entry["stepDetail"]
        if entry.get("aiCache") is not None:
            ai_cache[step_id] = entry["aiCache"]
    return step_detail_cache, ai_cache


def _write_plan_step_files(plan_key: str, step_detail_cache: dict, ai_cache: dict) -> None:
    """Write one file per step and prune files for steps that no longer exist."""
    plan_dir = _plan_dir(plan_key)
    os.makedirs(plan_dir, exist_ok=True)
    step_ids = set(step_detail_cache or {}) | set(ai_cache or {})

    for step_id in step_ids:
        entry = {
            "stepDetail": (step_detail_cache or {}).get(step_id),
            "aiCache": (ai_cache or {}).get(step_id),
        }
        path = os.path.join(plan_dir, f"{step_id}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(entry, f, ensure_ascii=False, indent=2)

    # NOTE: intentionally do NOT prune step files for step_ids absent from this
    # payload. A client (the frontend) may hold only a partial in-memory view of
    # the cache, and deleting on-disk content it is merely unaware of causes data
    # loss. Saves are additive/overwrite-by-step only; never delete-by-omission.


def _write_split(plans: dict[str, Any], active_plan_key: str | None) -> None:
    """Persist plans as a light index + per-step files."""
    index_plans: dict[str, Any] = {}
    for plan_key, plan in plans.items():
        plan = plan or {}
        _write_plan_step_files(
            plan_key,
            plan.get("stepDetailCache") or {},
            plan.get("aiCache") or {},
        )
        index_plans[plan_key] = {k: v for k, v in plan.items() if k not in HEAVY_FIELDS}

    # NOTE: intentionally do NOT delete step directories for plans absent from
    # this payload. The plans.json index is the source of truth for which plans
    # exist; load() only returns plans present in the index, so orphaned step
    # directories are harmless. Deleting them risks wiping all data if a client
    # ever saves an empty/partial `plans` object (e.g. before initial load).

    with open(PLANS_FILE, "w", encoding="utf-8") as f:
        json.dump({"plans": index_plans, "activePlanKey": active_plan_key},
                  f, ensure_ascii=False, indent=2)


@router.post("/api/cache/save")
async def save_cache(req: SaveCacheRequest):
    """Save all plan data, splitting heavy per-step caches into their own files."""
    try:
        _write_split(req.plans, req.activePlanKey)
        return {"ok": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/api/cache/load")
async def load_cache():
    """Load cached plan data, reassembling per-step caches from their files."""
    if not os.path.isfile(PLANS_FILE):
        return {"plans": {}, "activePlanKey": None}
    try:
        with open(PLANS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        return {"plans": {}, "activePlanKey": None}

    plans = data.get("plans", {}) or {}
    active_plan_key = data.get("activePlanKey")

    # Detect legacy plans.json that still embeds heavy caches inline and migrate.
    needs_migration = any(
        any(field in (plan or {}) for field in HEAVY_FIELDS)
        for plan in plans.values()
    )
    if needs_migration:
        _write_split(plans, active_plan_key)

    # Reassemble full plans from per-step files for the response.
    for plan_key, plan in plans.items():
        if plan is None:
            continue
        step_detail_cache, ai_cache = _read_step_caches(plan_key)
        plan["stepDetailCache"] = step_detail_cache
        plan["aiCache"] = ai_cache

    return {"plans": plans, "activePlanKey": active_plan_key}
