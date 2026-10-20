from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from services.curriculum import get_source
from services.course_refinement import build_refined_plan
from services.workbench_export import workbench_archive

router = APIRouter(prefix="/api/curriculum", tags=["continuous-learning"])


@router.get("")
async def course_summary():
    plan = build_refined_plan()
    return {"content_version":3, "title":plan["bookTitle"], "book_id":plan["bookId"], "steps":plan["steps"]}


@router.get("/source/{book_id}/{chunk_id}")
async def course_source(book_id: str, chunk_id: str):
    try:
        return get_source(book_id, chunk_id)
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/workbench")
async def download_workbench():
    try:
        payload = workbench_archive()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return Response(payload, media_type="application/zip", headers={"Content-Disposition": 'attachment; filename="learning-workbench.zip"'})
