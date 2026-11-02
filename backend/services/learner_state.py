"""读写学习者仓库里的产物与卡片，得到每个零件的四态。"""
from datetime import datetime, timezone
import json
import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
PART_IDS = [f"h{i:02d}" for i in range(1, 31)]


def resolve_mylm_dir():
    override = os.environ.get("MYLM_DIR")
    if override:
        return Path(override).expanduser()
    return REPO_ROOT / "learning_workbench" / "mylm"


def _read_json(path):
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return payload if isinstance(payload, dict) else None


def _parse_card(path):
    text = path.read_text(encoding="utf-8")
    meta, body = {}, text
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) == 3:
            for line in parts[1].strip().splitlines():
                if ":" in line:
                    key, value = line.split(":", 1)
                    meta[key.strip()] = value.strip()
            body = parts[2].strip()
    return meta, body


def write_card(part_id, text, milestone, mylm_dir=None):
    if part_id not in PART_IDS:
        raise ValueError(f"没有 {part_id} 这一件")
    body = (text or "").strip()
    if not body:
        raise ValueError("卡片不能为空")
    if len(body) > 4000:
        raise ValueError("卡片不能超过 4000 字")
    folder = Path(mylm_dir) if mylm_dir else resolve_mylm_dir()
    cards = folder / "cards"
    cards.mkdir(parents=True, exist_ok=True)
    meta = {
        "part": part_id,
        "milestone": milestone,
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "skipped": "false",
    }
    frontmatter = "\n".join(f"{key}: {value}" for key, value in meta.items())
    path = cards / f"{part_id}.md"
    temporary = cards / f".{part_id}.md.tmp"
    temporary.write_text(f"---\n{frontmatter}\n---\n{body}\n", encoding="utf-8")
    temporary.replace(path)
    return {"card": body, "card_meta": meta}


def read_part_state(mylm_dir=None):
    folder = Path(mylm_dir) if mylm_dir else resolve_mylm_dir()
    state = {}
    for part in PART_IDS:
        artifact = _read_json(folder / "artifacts" / f"{part}.json")
        card_path = folder / "cards" / f"{part}.md"
        card_meta, card_body = ({}, None)
        if card_path.exists():
            try:
                card_meta, card_body = _parse_card(card_path)
            except (OSError, ValueError):
                card_meta, card_body = {}, None
        if artifact and artifact.get("skipped"):
            status = "skipped"
        elif artifact and artifact.get("ok") is True:
            status = "done"
        elif card_body:
            status = "card_only"
        else:
            status = "todo"
        state[part] = {"status": status, "artifact": artifact,
                       "card": card_body, "card_meta": card_meta}
    return state
