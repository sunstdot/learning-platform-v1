import json
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

from routers.books import load_book
from services.step_generator import generate_steps_stream
from services.step_detail import generate_step_detail_stream, generate_radar_only
from services.llm_client import chat

router = APIRouter()


class GenerateStepsRequest(BaseModel):
    goal: str
    book_id: str


class StepDetailRequest(BaseModel):
    step: dict
    book_id: str
    detail_level: str = "normal"  # "normal" or "detailed"
    prior_steps: list[dict] = []


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    question: str
    step_title: str = ""
    step_objective: str = ""
    history: list[ChatMessage] = []
    prior_steps: list[dict] = []
    chapter_refs: list[str] = []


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
            prior_steps=req.prior_steps,
        ):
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
    if req.chapter_refs:
        context += f"原书对应章节：{'、'.join(req.chapter_refs)}\n"
    if req.prior_steps:
        prior_lines = [
            f"- {s.get('step_id', '')}: {s.get('title', '')}"
            + (f"（已产出：{s['deliverable']}）" if s.get("deliverable") else "")
            for s in req.prior_steps[-8:]
        ]
        context += "学习者此前已完成的前序步骤（禁止从零重写这些模块，直接 import 或用一句话衔接）：\n" + "\n".join(prior_lines) + "\n"

    system_prompt = (
        "你是一个面向非科班学习者的 AI 导师，帮助用户用最短时间吃透核心概念、干中学。"
        "核心原则：1) 延续统一的「文字接龙工厂流水线」心智模型，不每步换无关比喻；"
        "2) 聚焦增量：前序步骤已经实现的模块（如分词器、DataLoader、GPTModel、交叉熵损失）不要重抄代码或重讲定义，用括号一句话提醒即可；"
        "3) 遇到新专业词先用括号写一句大白话，再给 2-3 个数字的极小手算例子，最后给只包含本步新增逻辑的精简代码（10-30行）和中文注释；"
        "4) 主动点明这里对应原书哪一节，告诉学习者先看哪段最划算。"
        "用中文回答。"
    )
    if context:
        system_prompt += f"\n\n当前上下文：\n{context}"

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
