"""学习台接口：阶梯、单零件、相册、教练。"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from services import ladder, learner_state, ladder_coach
from services.llm_client import async_chat

router = APIRouter(prefix="/api/ladder", tags=["ladder"])

chat_fn = async_chat


class CoachRequest(BaseModel):
    action: str
    part_id: str
    error: str | None = None
    code: str | None = None


class CardRequest(BaseModel):
    text: str


@router.get("")
async def ladder_overview():
    return ladder.overview(learner_state.read_part_state())


@router.get("/parts/{part_id}")
async def ladder_part(part_id: str):
    try:
        return ladder.part_detail(part_id, learner_state.read_part_state())
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.put("/parts/{part_id}/card")
async def save_card(part_id: str, req: CardRequest):
    try:
        detail = ladder.part_detail(part_id, learner_state.read_part_state())
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    try:
        return learner_state.write_card(part_id, req.text, detail["milestone"])
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/album")
async def ladder_album():
    folder = learner_state.resolve_mylm_dir() / "artifacts" / "album"
    shots = []
    if folder.is_dir():
        for path in sorted(folder.glob("*.txt")):
            try:
                shots.append({"part": path.stem, "text": path.read_text(encoding="utf-8")})
            except (OSError, ValueError):
                # 非 UTF-8 的 .txt 会抛 UnicodeDecodeError（ValueError 子类）：跳过这一张，不拖垮整个相册。
                continue
    return {"prompt": ladder.load_parts()["album_prompt"], "shots": shots}


@router.post("/coach")
async def ladder_coach_endpoint(req: CoachRequest):
    try:
        system, messages = ladder_coach.build_messages(
            req.action, req.part_id, {"error": req.error, "code": req.code},
            learner_state.read_part_state())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    try:
        answer = await chat_fn(messages=messages, system_prompt=system)
        if not answer:
            raise HTTPException(status_code=502, detail="AI 返回了空响应，请稍后重试")
        return {"answer": answer}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail="AI 暂时不可用；阶梯、零件正文与本地实验不受影响。") from exc
