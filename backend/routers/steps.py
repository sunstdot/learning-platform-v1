import json
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sse_starlette.sse import EventSourceResponse

from routers.books import load_book
from services.step_generator import generate_steps_stream
from services.step_detail import generate_step_detail_stream, generate_radar_only
from services.llm_client import chat
from prompts.chat_tutor import get_chat_tutor_system_prompt

router = APIRouter()


class GenerateStepsRequest(BaseModel):
    goal: str
    book_id: str


class StepDetailRequest(BaseModel):
    step: dict
    book_id: str
    detail_level: str = "normal"  # "normal" or "detailed"
    previous_steps: list[dict] = Field(default_factory=list)
    learning_context: list[dict] = Field(default_factory=list)


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    question: str
    step_title: str = ""
    step_objective: str = ""
    history: list[ChatMessage] = []
    learning_context: list[dict] = Field(default_factory=list)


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
        async for evt in generate_step_detail_stream(
            req.step,
            book_data,
            detail_level=req.detail_level,
            previous_steps=req.previous_steps,
            learning_context=req.learning_context,
        ):
            yield {
                "event": evt["event"],
                "data": json.dumps(evt["data"], ensure_ascii=False),
            }

    return EventSourceResponse(event_generator())


@router.post("/api/chat")
async def api_chat(req: ChatRequest):
    system_prompt = get_chat_tutor_system_prompt(
        req.step_title, req.step_objective, req.learning_context
    )

    # Build messages: history + current question
    messages = [{"role": m.role, "content": m.content} for m in req.history]
    messages.append({"role": "user", "content": req.question})

    try:
        answer = chat(
            messages=messages,
            system_prompt=system_prompt,
        )
        if not answer:
            raise HTTPException(status_code=502, detail="AI 模型返回了空响应，请稍后重试")
        return {"answer": answer}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI 对话失败: {str(e)}")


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
