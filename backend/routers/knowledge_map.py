import json
import os
from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel

from services.book_wiki_exporter import (
    export_book_to_wiki,
    wiki_dir_exists,
    graph_exists,
    get_graph_path,
    WIKI_BASE,
)

router = APIRouter()

# Track in-progress exports to avoid double-running
_exporting: set[str] = set()


class ExportStatus(BaseModel):
    wiki_exported: bool
    graph_ready: bool
    wiki_dir: str
    graph_path: str
    cli_command: str


@router.get("/api/knowledge-map/{book_id}/status")
async def get_status(book_id: str) -> ExportStatus:
    wiki_dir = os.path.join(WIKI_BASE, book_id)
    graph_path = get_graph_path(book_id)
    cli_command = f'claude -p "/understand-knowledge {wiki_dir} --language zh"'
    return ExportStatus(
        wiki_exported=wiki_dir_exists(book_id),
        graph_ready=graph_exists(book_id),
        wiki_dir=wiki_dir,
        graph_path=graph_path,
        cli_command=cli_command,
    )


@router.post("/api/knowledge-map/{book_id}/export")
async def export_wiki(book_id: str, background_tasks: BackgroundTasks):
    """Export book to wiki format. Runs in background to avoid request timeout."""
    if book_id in _exporting:
        return {"status": "already_running"}

    _exporting.add(book_id)  # add synchronously before returning

    def _run():
        try:
            export_book_to_wiki(book_id)
        finally:
            _exporting.discard(book_id)

    background_tasks.add_task(_run)
    return {"status": "started"}


@router.get("/api/knowledge-map/{book_id}/export-progress")
async def export_progress(book_id: str):
    """Poll whether export is complete."""
    return {
        "running": book_id in _exporting,
        "done": wiki_dir_exists(book_id),
    }


@router.get("/api/knowledge-map/{book_id}/graph")
async def get_graph(book_id: str):
    """Return the knowledge-graph.json content produced by /understand-knowledge."""
    if not graph_exists(book_id):
        raise HTTPException(
            status_code=404,
            detail="Graph not found. Run /understand-knowledge first.",
        )
    graph_path = get_graph_path(book_id)
    with open(graph_path, "r", encoding="utf-8") as f:
        return json.load(f)
