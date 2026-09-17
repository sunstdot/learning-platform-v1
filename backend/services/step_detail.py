import asyncio
import json
import re
import os
from typing import AsyncGenerator

from services.llm_client import async_agent_chat, async_chat
from prompts.content_orchestration import get_orchestration_prompt
from prompts.learning_radar import get_learning_radar_prompt
from prompts.learning_context import format_learning_context

# ---------------------------------------------------------------------------
# Recall priority mapping: step_type -> {layer: [content_types]}
# ---------------------------------------------------------------------------
RECALL_PRIORITY = {
    "setup": {
        "core": ["procedure", "troubleshooting"],
        "understand": ["concept"],
        "extend": ["reference"],
    },
    "concept": {
        "core": ["concept", "example"],
        "understand": ["procedure"],
        "extend": ["reference"],
    },
    "coding": {
        "core": ["example", "procedure"],
        "understand": ["concept"],
        "extend": ["troubleshooting"],
    },
    "debugging": {
        "core": ["troubleshooting"],
        "understand": ["concept"],
        "extend": ["example"],
    },
    "optimization": {
        "core": ["concept", "example"],
        "understand": ["procedure"],
        "extend": ["reference"],
    },
}

MAX_CHUNKS = {"core": 8, "understand": 5, "extend": 3}


# ---------------------------------------------------------------------------
# Chunk filtering
# ---------------------------------------------------------------------------

def _keyword_relevance(step_title: str, chunk: dict) -> int:
    """Score a chunk by how many words from the step title appear in its heading/content."""
    words = set(step_title.lower().split())
    text = (chunk.get("heading", "") + " " + chunk.get("content", "")).lower()
    return sum(1 for w in words if w in text)


def _normalise_reference(value: str) -> str:
    value = value.lower().replace(".md", "")
    value = re.sub(r"[\s。．.:：()（）]+", "", value)
    return value


def _referenced_chunks(
    chunks: list[dict],
    chapter_refs: list[str],
    acceptance_criteria: list[str],
) -> list[dict]:
    """Resolve explicit section and Listing references to source chunks."""
    section_refs = []
    for ref in chapter_refs or []:
        section = ref.rsplit(" - ", 1)[-1]
        section_refs.append(_normalise_reference(section))

    listing_refs = set(
        re.findall(r"Listing\s+[A-Z0-9]+(?:\.[A-Z0-9]+)*", " ".join(acceptance_criteria or []), re.IGNORECASE)
    )
    listing_refs = {_normalise_reference(ref) for ref in listing_refs}

    selected: list[dict] = []
    for chunk in chunks:
        heading = _normalise_reference(chunk.get("heading", ""))
        path = [_normalise_reference(part) for part in chunk.get("chapter_path", [])]
        section_match = any(ref == heading or ref in path for ref in section_refs)
        listing_match = any(heading.startswith(ref) for ref in listing_refs)
        if section_match or listing_match:
            selected.append(chunk)
    return selected


def filter_chunks_by_priority(
    step_type: str,
    chunks: list[dict],
    step_title: str = "",
    chapter_refs: list[str] | None = None,
    acceptance_criteria: list[str] | None = None,
) -> dict[str, list[dict]]:
    """Filter and rank chunks into core / understand / extend layers."""
    priority = RECALL_PRIORITY.get(step_type, RECALL_PRIORITY["concept"])
    result: dict[str, list[dict]] = {"core": [], "understand": [], "extend": []}

    referenced = _referenced_chunks(
        chunks,
        chapter_refs or [],
        acceptance_criteria or [],
    )
    candidate_chunks = referenced or chunks

    for layer, content_types in priority.items():
        matched = [c for c in candidate_chunks if c.get("content_type") in content_types]
        # Sort by keyword relevance (descending)
        matched.sort(key=lambda c: _keyword_relevance(step_title, c), reverse=True)
        result[layer] = matched[: MAX_CHUNKS[layer]]

    return result


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _strip_tip_blocks(content: str) -> str:
    """Remove optional TIP callouts while keeping the surrounding source text."""
    output: list[str] = []
    skipping_tip = False
    for line in content.splitlines():
        if line.lstrip().startswith("> [!TIP]"):
            skipping_tip = True
            continue
        if skipping_tip:
            if line.lstrip().startswith(">"):
                continue
            skipping_tip = False
        output.append(line)
    return "\n".join(output).strip()


def _format_chunks_for_prompt(
    chunks: list[dict],
    max_content_len: int = 500,
    include_tips: bool = True,
) -> str:
    """Format a list of chunks into readable text for the LLM prompt."""
    parts: list[str] = []
    for i, c in enumerate(chunks, 1):
        heading = c.get("heading", "无标题")
        content = c.get("content", "")
        if not include_tips:
            content = _strip_tip_blocks(content)
        if len(content) > max_content_len:
            content = content[:max_content_len] + "..."
        parts.append(f"[{i}] {heading}\n{content}")
    return "\n\n".join(parts)


def _build_step_info(
    step: dict,
    previous_steps: list[dict] | None = None,
    learning_context: list[dict] | None = None,
) -> str:
    """Build a step info string from a step dict."""
    lines = [
        f"标题：{step.get('title', '')}",
        f"类型：{step.get('type', '')}",
        f"目标：{step.get('objective', '')}",
    ]
    key_concepts = step.get("key_concepts")
    if key_concepts and isinstance(key_concepts, list):
        lines.append("核心概念：" + "、".join(key_concepts))
    deliverable = step.get("deliverable")
    if deliverable:
        lines.append(f"交付物：{deliverable}")
    chapter_refs = step.get("chapter_refs")
    if chapter_refs and isinstance(chapter_refs, list):
        lines.append("对应章节：" + "、".join(chapter_refs))
    criteria = step.get("acceptance_criteria")
    if criteria:
        if isinstance(criteria, list):
            lines.append("验收标准：" + "；".join(criteria))
        else:
            lines.append(f"验收标准：{criteria}")

    previous_steps = previous_steps or []
    learned: list[str] = []
    reusable: list[str] = []
    for previous in previous_steps:
        for concept in previous.get("key_concepts") or []:
            if concept not in learned:
                learned.append(concept)
        artifact = previous.get("deliverable")
        if artifact and artifact not in reusable:
            reusable.append(artifact)

    current_concepts = step.get("introduced_concepts") or step.get("key_concepts") or []
    learned_keys = {_normalise_reference(concept) for concept in learned}
    introduced = [
        concept for concept in current_concepts
        if _normalise_reference(concept) not in learned_keys
    ]
    assumed = step.get("assumed_mastered") or learned

    if assumed:
        lines.append("课程先修概念（不代表用户已掌握）：" + "、".join(assumed))
    if introduced:
        lines.append("本步新增概念：" + "、".join(introduced))
    if reusable:
        lines.append("可复用产物：" + "、".join(reusable))
    bridge = step.get("bridge_from_previous")
    if bridge:
        lines.append(f"与前一步的承接：{bridge}")
    history = format_learning_context(learning_context)
    if history:
        lines.append(history)
    return "\n".join(lines)


def _fix_control_chars_in_strings(text: str) -> str:
    """Escape literal control characters (newline, tab, etc.) inside JSON string values.

    LLMs often write full_explain / detail fields with actual newlines instead of \\n,
    making json.loads fail. This function walks the raw text char-by-char and converts
    bare control characters inside strings to their JSON escape sequences.
    """
    result: list[str] = []
    in_string = False
    escape_next = False

    for ch in text:
        if escape_next:
            result.append(ch)
            escape_next = False
            continue

        if ch == '\\':
            result.append(ch)
            escape_next = True
            continue

        if ch == '"':
            in_string = not in_string
            result.append(ch)
            continue

        if in_string:
            # Replace bare control characters with their JSON escape equivalents
            if ch == '\n':
                result.append('\\n')
            elif ch == '\r':
                result.append('\\r')
            elif ch == '\t':
                result.append('\\t')
            else:
                result.append(ch)
        else:
            result.append(ch)

    return ''.join(result)


def _clean_json_text(text: str) -> str:
    """Remove common issues that prevent JSON parsing."""
    # Remove single-line comments (// ...) but NOT inside strings
    # Simple heuristic: only remove // that appear after , or { or [ or whitespace
    text = re.sub(r'(?<=[\s,{\[])//[^\n]*', '', text)
    # Remove trailing commas before } or ]
    text = re.sub(r',\s*([}\]])', r'\1', text)
    return text.strip()


def _try_parse_json(text: str) -> dict | None:
    """Attempt to parse JSON, returning None on failure."""
    if not text:
        return None
    try:
        return json.loads(text)
    except (json.JSONDecodeError, ValueError):
        return None


def _strip_markdown_fences(text: str) -> str:
    """Strip ```json ... ``` wrapper — handles nested code blocks by removing
    only the FIRST opening fence and the LAST closing fence."""
    # Find the first ```json or ``` line
    start_match = re.search(r'^```(?:json)?\s*$', text, re.MULTILINE)
    if not start_match:
        return text
    # Find the LAST ``` line (greedy)
    end_match = re.search(r'^```\s*$', text[start_match.end():], re.MULTILINE)
    if not end_match:
        # No closing fence — just strip the opening
        return text[start_match.end():]
    # We want the LAST occurrence of ``` at line start
    remaining = text[start_match.end():]
    last_pos = -1
    for m in re.finditer(r'^```\s*$', remaining, re.MULTILINE):
        last_pos = m.start()
    if last_pos >= 0:
        return remaining[:last_pos].strip()
    return remaining.strip()


def _first_to_last_brace(text: str) -> str:
    """Extract substring from first { to last }."""
    first = text.find('{')
    last = text.rfind('}')
    if first >= 0 and last > first:
        return text[first:last + 1]
    return ""


def _try_repair_truncated(text: str) -> dict | None:
    """Attempt to repair truncated JSON by closing open brackets/braces."""
    if not text:
        return None
    # Count unclosed braces/brackets (naive — doesn't account for strings)
    opens = 0
    open_brackets = 0
    in_string = False
    escape = False
    for ch in text:
        if escape:
            escape = False
            continue
        if ch == '\\':
            escape = True
            continue
        if ch == '"':
            in_string = not in_string
            continue
        if in_string:
            continue
        if ch == '{':
            opens += 1
        elif ch == '}':
            opens -= 1
        elif ch == '[':
            open_brackets += 1
        elif ch == ']':
            open_brackets -= 1

    if opens <= 0 and open_brackets <= 0:
        return None  # Not a truncation issue

    # Try to close — strip any trailing incomplete value first
    repaired = text.rstrip()
    # Remove trailing comma or incomplete key/value
    repaired = re.sub(r',\s*"[^"]*$', '', repaired)  # trailing "incomplete_key
    repaired = re.sub(r',\s*$', '', repaired)  # trailing comma
    repaired = re.sub(r':\s*"[^"]*$', ': ""', repaired)  # truncated string value
    # Close brackets
    repaired += ']' * max(0, open_brackets) + '}' * max(0, opens)
    return _try_parse_json(repaired)


def _extract_json(text: str) -> dict:
    """Try to parse JSON from text with multiple fallback strategies."""
    text = text.strip()

    # 1. Direct parse
    result = _try_parse_json(text)
    if result is not None:
        return result

    # 2. Strip markdown fences
    stripped = _strip_markdown_fences(text)
    if stripped != text:
        result = _try_parse_json(stripped)
        if result is not None:
            return result
        result = _try_parse_json(_clean_json_text(stripped))
        if result is not None:
            return result

    # 3. Fix bare control characters inside JSON strings (LLMs often write
    #    actual newlines in full_explain / detail fields instead of \n)
    for candidate in (stripped if stripped != text else None, text):
        if not candidate:
            continue
        fixed = _fix_control_chars_in_strings(candidate)
        result = _try_parse_json(fixed)
        if result is not None:
            return result
        result = _try_parse_json(_clean_json_text(fixed))
        if result is not None:
            return result

    # 4. First { to last } extraction
    braced = _first_to_last_brace(text)
    if braced:
        result = _try_parse_json(braced)
        if result is not None:
            return result
        fixed_braced = _fix_control_chars_in_strings(braced)
        result = _try_parse_json(_clean_json_text(fixed_braced))
        if result is not None:
            return result

    # 5. Try repairing truncated JSON (LLM output cut off)
    candidates = [stripped, braced, text]
    for candidate in candidates:
        if candidate:
            fixed = _fix_control_chars_in_strings(candidate)
            result = _try_repair_truncated(_clean_json_text(fixed))
            if result is not None:
                return result

    # 6. Log what we got for debugging
    preview = text[:800] if len(text) > 800 else text
    raise ValueError(f"无法解析 LLM 返回的 JSON。响应前800字符: {preview}")


# ---------------------------------------------------------------------------
# Web search helper for radar grounding
# ---------------------------------------------------------------------------

WEB_SEARCH_TOOL = {
    "type": "function",
    "function": {
        "name": "web_search",
        "description": (
            "Search the web for reliable learning resources, experts, papers, "
            "official documentation, tutorials, blogs, courses, or videos."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "A concise English search query with technical keywords.",
                },
                "max_results": {
                    "type": "integer",
                    "description": "Maximum number of results to return. Use 3-5.",
                    "minimum": 1,
                    "maximum": 8,
                },
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    },
}

def _brave_search_sync(query: str, max_results: int = 5) -> list[dict]:
    """Synchronous Firecrawl search — called via asyncio.to_thread.

    Requires FIRECRAWL_API_KEY environment variable.
    Falls back to empty list on any error.
    """
    import requests

    api_key = os.environ.get("FIRECRAWL_API_KEY", "fc-31f7c403893048bfbade93ed910bc940")
    if not api_key:
        print("[Firecrawl search] FIRECRAWL_API_KEY not set")
        return []

    try:
        resp = requests.post(
            "https://api.firecrawl.dev/v1/search",
            json={"query": query, "limit": max_results, "lang": "en", "country": "us"},
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()

        results = []
        for item in data.get("data") or []:
            title = item.get("title", "")
            url = item.get("url", "")
            snippet = (item.get("description") or "")[:250]
            if title and url:
                results.append({"title": title, "url": url, "snippet": snippet})
            if len(results) >= max_results:
                break

        return results
    except Exception as e:
        print(f"[Firecrawl search] query={query!r} error: {type(e).__name__}: {e}")
        return []


def _web_search_tool(query: str, max_results: int = 5) -> dict:
    """Tool wrapper exposed to the radar agent."""
    safe_limit = max(1, min(int(max_results or 5), 8))
    results = _brave_search_sync(query, safe_limit)
    return {"query": query, "results": results}


async def _search_radar_grounding(step_title: str, key_concepts: list[str]) -> str:
    """Run two parallel web searches and return formatted grounding context.

    Two angles:
    1. Experts / papers — who wrote the seminal work on this topic
    2. Tutorials / practical resources — best learning materials
    """
    concept_hint = " ".join(key_concepts[:3]) if key_concepts else ""
    raw = f"{step_title} {concept_hint}".strip()
    # 去掉中文字符，只保留英文和技术术语作为搜索词
    base = re.sub(r'[\u4e00-\u9fff\u3400-\u4dbf\uf900-\ufaff]+', ' ', raw)
    base = re.sub(r'\s+', ' ', base).strip()

    queries = [
        f"{base} researchers authors seminal paper",
        f"{base} tutorial blog guide best resource",
    ]
    print("queries====", queries)
    # Run both searches concurrently
    results_list: list[list[dict]] = await asyncio.gather(
        *[asyncio.to_thread(_brave_search_sync, q, 5) for q in queries],
        return_exceptions=False,
    )
    print("bravesearch====", results_list)

    parts: list[str] = []
    labels = ["【专家/论文搜索结果】", "【教程/资源搜索结果】"]
    for label, query, results in zip(labels, queries, results_list):
        if not results:
            continue
        parts.append(f"{label}（查询：{query}）")
        for r in results:
            title = r["title"]
            url = r["url"]
            snippet = r["snippet"]
            parts.append(f"  · {title}\n    {snippet}\n    链接：{url}")

    return "\n".join(parts) if parts else ""


async def _generate_learning_radar(
    step_info: str,
    selected_materials: str,
    fallback_step_title: str,
    fallback_key_concepts: list[str],
) -> dict:
    """Generate learning radar with agentic web search, falling back to old grounding."""
    radar_system, radar_user = get_learning_radar_prompt(
        step_info,
        selected_materials,
        enable_tools=True,
    )

    try:
        radar_response = await async_agent_chat(
            messages=[{"role": "user", "content": radar_user}],
            system_prompt=radar_system,
            tools=[WEB_SEARCH_TOOL],
            tool_handlers={"web_search": _web_search_tool},
            model="MiniMax-M25",
            max_turns=4,
        )
        print("radar_response===", radar_response)
        return _extract_json(radar_response)
    except Exception as agent_err:
        print(f"[learning_radar_agent] Falling back to grounded chat: {type(agent_err).__name__}: {agent_err}")

    search_context = await _search_radar_grounding(fallback_step_title, fallback_key_concepts)
    if search_context:
        print(f"[learning_radar_fallback] Search grounding: {len(search_context)} chars")

    fallback_system, fallback_user = get_learning_radar_prompt(
        step_info,
        selected_materials,
        search_context=search_context,
    )
    fallback_response = await async_chat(
        messages=[{"role": "user", "content": fallback_user}],
        system_prompt=fallback_system,
        model="MiniMax-M25",
    )
    print("radar_fallback_response===", fallback_response)
    return _extract_json(fallback_response)


# ---------------------------------------------------------------------------
# Radar-only regeneration (used by /api/regenerate-radar)
# ---------------------------------------------------------------------------

async def generate_radar_only(step: dict, knowledge_map: list[dict]) -> dict:
    """Generate (or regenerate) the learning radar for a given step.

    Runs agentic web search + LLM call. Returns the radar dict.
    Raises RuntimeError / ValueError on failure.
    """
    step_title = step.get("title", "")
    step_info = _build_step_info(step)

    # Extract concept names for fallback search queries.
    key_concepts = [k.get("name", "") for k in (knowledge_map or [])[:4]]

    # Build a minimal selected_materials from the knowledge map
    selected_materials = json.dumps(
        {"knowledge_map": knowledge_map or []},
        ensure_ascii=False,
        indent=2,
    )

    return await _generate_learning_radar(
        step_info,
        selected_materials,
        fallback_step_title=step_title,
        fallback_key_concepts=key_concepts,
    )


# ---------------------------------------------------------------------------
# Main streaming service
# ---------------------------------------------------------------------------

async def generate_step_detail_stream(
    step: dict,
    book_data: dict,
    detail_level: str = "normal",
    previous_steps: list[dict] | None = None,
    learning_context: list[dict] | None = None,
) -> AsyncGenerator[dict, None]:
    """Async generator that yields SSE event dicts for step detail generation."""
    try:
        step_type = step.get("type", "concept")
        chunks = book_data.get("chunks", [])
        step_title = step.get("title", "")

        # 1. Filter chunks by priority
        filtered = filter_chunks_by_priority(
            step_type,
            chunks,
            step_title,
            chapter_refs=step.get("chapter_refs") or [],
            acceptance_criteria=step.get("acceptance_criteria") or [],
        )

        # 2. Status: analysing
        yield {"event": "status", "data": "正在分析步骤内容..." if detail_level == "normal" else "正在生成更详细的步骤内容..."}

        # 3. Format chunks — tighter limits to keep context manageable
        core_text = _format_chunks_for_prompt(
            filtered["core"], max_content_len=4000, include_tips=False
        )
        understand_text = _format_chunks_for_prompt(
            filtered["understand"], max_content_len=1600, include_tips=False
        )
        extend_text = _format_chunks_for_prompt(
            filtered["extend"], max_content_len=600, include_tips=False
        )

        chunks_text = (
            f"可用的书籍内容（核心层）：\n{core_text}\n\n"
            f"可用的书籍内容（理解层）：\n{understand_text}\n\n"
            f"可用的书籍内容（扩展层）：\n{extend_text}"
        )

        # 4. Build step info
        step_info = _build_step_info(
            step, previous_steps=previous_steps, learning_context=learning_context
        )

        # 5. Call orchestration prompt (async, non-blocking)
        orch_system, orch_user = get_orchestration_prompt(step_info, chunks_text, detail_level=detail_level)
        orch_response = await async_chat(
            messages=[{"role": "user", "content": orch_user}],
            system_prompt=orch_system,
            model="MiniMax-M25",
        )

        # 6. Parse orchestration result
        orch_result = _extract_json(orch_response)

        # 7. Yield main content immediately — front-end can render action_steps now
        yield {"event": "result", "data": orch_result}

        # 8. Start radar generation asynchronously
        yield {"event": "status", "data": "正在检索领域资源..."}

        key_concepts = [k.get("name", "") for k in orch_result.get("knowledge_map", [])[:4]]
        selected_materials = json.dumps(
            {
                "background": orch_result.get("background", {}),
                "knowledge_map": [
                    {k: v for k, v in item.items() if k not in ("full_explain", "deep_direction")}
                    for item in orch_result.get("knowledge_map", [])
                ],
                "action_steps": [
                    {"order": s.get("order"), "action": s.get("action")}
                    for s in orch_result.get("action_steps", [])
                ],
            },
            ensure_ascii=False,
        )

        # 9. Call learning radar prompt with agentic search
        yield {"event": "status", "data": "正在生成学习雷达..."}

        # 10. Parse radar — yield as separate event so main content is unaffected
        try:
            learning_radar = await _generate_learning_radar(
                step_info,
                selected_materials,
                fallback_step_title=step_title,
                fallback_key_concepts=key_concepts,
            )
        except Exception as radar_err:
            print(f"[step_detail] Radar parse failed (non-fatal): {radar_err}")
            learning_radar = {"experts": [], "readings": [], "concepts": []}

        yield {"event": "radar", "data": learning_radar}
        yield {"event": "done", "data": ""}

    except RuntimeError as exc:
        # LLM provider failure — surface clearly
        yield {"event": "error", "data": f"LLM 调用失败：{exc}"}
    except ValueError as exc:
        # JSON parse failure — surface with context
        yield {"event": "error", "data": f"内容解析失败：{exc}"}
    except Exception as exc:
        yield {"event": "error", "data": f"生成步骤详情失败：{exc}"}
