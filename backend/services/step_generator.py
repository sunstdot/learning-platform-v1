import json
import re
from typing import Any, AsyncGenerator

from prompts.task_decomposition import get_task_decomposition_prompt
from services.llm_client import stream_chat
from services.course_refinement import BOOK_ID, load_original, build_refined_plan


def extract_toc(book_data: dict) -> str:
    """Extract a table of contents string from parsed book data.

    Takes a dict with a "chunks" list. Each chunk may have a "heading"
    and a "level" (int). Returns unique headings indented by level.
    """
    seen: set[str] = set()
    lines: list[str] = []

    for chunk in book_data.get("chunks", []):
        heading = chunk.get("heading", "")
        if not heading or heading in seen:
            continue
        seen.add(heading)
        level = chunk.get("level", 1)
        indent = "  " * (level - 1)
        lines.append(f"{indent}{heading}")

    return "\n".join(lines)


def _clean_json_text(text: str) -> str:
    """Remove common issues that prevent JSON parsing."""
    text = re.sub(r'//[^\n]*', '', text)
    text = re.sub(r',\s*([}\]])', r'\1', text)
    return text.strip()


def _parse_steps_json(text: str) -> list[dict[str, Any]]:
    """Try to parse a JSON array from text with multiple fallback strategies."""
    text = text.strip()

    # 1. Direct parse
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        pass

    # 2. Extract from ```json ... ``` block
    match = re.search(r"```(?:json)?\s*\n?(.*?)```", text, re.DOTALL)
    if match:
        candidate = match.group(1).strip()
        try:
            return json.loads(candidate)
        except (json.JSONDecodeError, TypeError):
            pass
        try:
            return json.loads(_clean_json_text(candidate))
        except (json.JSONDecodeError, TypeError):
            pass

    # 3. Clean full text and retry
    try:
        return json.loads(_clean_json_text(text))
    except (json.JSONDecodeError, TypeError):
        pass

    # 4. Find outermost [ ... ]
    bracket_match = re.search(r'\[', text)
    if bracket_match:
        start = bracket_match.start()
        depth = 0
        end = start
        for i in range(start, len(text)):
            if text[i] == '[':
                depth += 1
            elif text[i] == ']':
                depth -= 1
                if depth == 0:
                    end = i + 1
                    break
        candidate = text[start:end]
        try:
            return json.loads(candidate)
        except (json.JSONDecodeError, TypeError):
            pass
        try:
            return json.loads(_clean_json_text(candidate))
        except (json.JSONDecodeError, TypeError):
            pass

    raise ValueError(f"无法解析步骤 JSON。响应前500字符: {text[:500]}")


async def generate_steps_stream(
    goal: str, book_data: dict
) -> AsyncGenerator[dict[str, Any], None]:
    """Async generator that yields SSE event dicts for step generation."""
    try:
        if book_data.get("book_id") == BOOK_ID:
            course = load_original()
            if "".join(goal.split()) == "".join(course["goal"].split()):
                yield {"event": "status", "data": "正在载入原课程及内容优化..."}
                yield {"event": "steps", "data": build_refined_plan()["steps"]}
                yield {"event": "done", "data": ""}
                return
        # Step 1: Extract TOC
        toc = extract_toc(book_data)

        # Step 2: Build prompt
        system_prompt, user_message = get_task_decomposition_prompt(goal, toc)
        messages = [{"role": "user", "content": user_message}]

        # Step 3: Yield initial status
        yield {"event": "status", "data": "正在分析学习目标..."}

        # Step 4 & 5: Stream LLM response and accumulate
        full_response = ""
        chunk_count = 0
        status_sent = False

        for chunk in stream_chat(messages, system_prompt):
            full_response += chunk
            chunk_count += 1
            # Yield a periodic status update once after some chunks arrive
            if not status_sent and chunk_count >= 3:
                yield {"event": "status", "data": "正在生成学习步骤..."}
                status_sent = True

        # Step 6: Parse JSON from the full response
        try:
            parsed_steps = _parse_steps_json(full_response)
        except (json.JSONDecodeError, TypeError, ValueError) as e:
            yield {"event": "error", "data": f"解析步骤失败: {e}"}
            return

        # Step 7: Yield the parsed steps
        yield {"event": "steps", "data": parsed_steps}

        # Step 8: Done
        yield {"event": "done", "data": ""}

    except Exception as e:
        yield {"event": "error", "data": f"生成步骤失败: {e}"}
