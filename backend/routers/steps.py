import json
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Literal
from sse_starlette.sse import EventSourceResponse

from routers.books import load_book
from services.step_generator import generate_steps_stream
from services.step_detail import generate_step_detail_stream, generate_radar_only
from services.llm_client import async_chat
from services.curriculum import BOOK_ID, build_tutor_context
from prompts.continuous_learning import teaching_system_prompt
from services.course_refinement import refined_tutor_context

router = APIRouter()


class GenerateStepsRequest(BaseModel):
    goal: str
    book_id: str


class StepDetailRequest(BaseModel):
    step: dict
    book_id: str
    detail_level: str = "normal"  # "normal" or "detailed"


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    question: str
    step_title: str = ""
    step_objective: str = ""
    history: list[ChatMessage] = Field(default_factory=list)
    book_id: str = ""
    step_id: str = ""
    session_id: str = ""
    learning_state: dict = Field(default_factory=dict)
    content_version: int = 0
    action_index: int = 0


class RegenerateRadarRequest(BaseModel):
    step: dict
    knowledge_map: list = []


class WebSearchRequest(BaseModel):
    query: str
    max_results: int = 8


@router.post("/api/generate-steps")
async def api_generate_steps(req: GenerateStepsRequest):
    book_data = load_book(req.book_id)

    async def event_generator():
        async for evt in generate_steps_stream(req.goal, book_data):
            yield {
                "event": evt["event"],
                "data": json.dumps(evt["data"], ensure_ascii=False),
            }

    return EventSourceResponse(event_generator())


@router.post("/api/step-detail")
async def api_step_detail(req: StepDetailRequest):
    book_data = load_book(req.book_id)

    async def event_generator():
        async for evt in generate_step_detail_stream(req.step, book_data, detail_level=req.detail_level):
            yield {
                "event": evt["event"],
                "data": json.dumps(evt["data"], ensure_ascii=False),
            }

    return EventSourceResponse(event_generator())


@router.post("/api/chat")
async def api_chat(req: ChatRequest):
    context = ""
    if req.step_title:
        context = f"当前学习步骤：{req.step_title}\n"
    if req.step_objective:
        context += f"步骤目标：{req.step_objective}\n"

    system_prompt = teaching_system_prompt()
    if req.book_id == BOOK_ID and req.step_id:
        try:
            if req.content_version == 3:
                context = refined_tutor_context(req.book_id, req.step_id, req.action_index, req.learning_state)
            else:
                context = build_tutor_context(req.book_id, req.step_id, req.session_id, req.learning_state)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
    if context:
        system_prompt += f"\n\n当前上下文：\n{context}"

    # Build messages: history + current question
    messages = [{"role": m.role, "content": m.content} for m in req.history[-10:]]
    messages.append({"role": "user", "content": req.question})

    try:
        answer = await async_chat(
            messages=messages,
            system_prompt=system_prompt,
        )
        if not answer:
            raise HTTPException(status_code=502, detail="AI 模型返回了空响应，请稍后重试")
        return {"answer": answer}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=503, detail="AI 暂时不可用，请检查后端模型配置后重试。课程正文、原书和实验仍可继续使用。") from e


@router.post("/api/regenerate-radar")
async def api_regenerate_radar(req: RegenerateRadarRequest):
    """Regenerate learning radar for a step using Brave search grounding."""
    try:
        radar = await generate_radar_only(req.step, req.knowledge_map)
        return {"learning_radar": radar}
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"雷达重新生成失败: {str(e)}")


@router.post("/api/web-search")
async def api_web_search(req: WebSearchRequest):
    """Search the web using DuckDuckGo and return results."""
    try:
        from services.step_detail import _brave_search_sync
        results = _brave_search_sync(req.query, max_results=req.max_results)
        return {"results": results, "query": req.query}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"搜索失败: {str(e)}")
