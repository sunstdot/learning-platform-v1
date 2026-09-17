import json
import os
import re
from collections import defaultdict, deque

from prompts.content_type_annotation import get_annotation_prompt
from services.llm_client import chat


# ---------------------------------------------------------------------------
# Step 1: Markdown splitter
# ---------------------------------------------------------------------------

def _heading_matches(content: str) -> list[dict]:
    """Return headings that are outside fenced code blocks."""
    matches: list[dict] = []
    offset = 0
    fence_marker: str | None = None

    for line in content.splitlines(keepends=True):
        stripped = line.lstrip()
        fence = re.match(r"(`{3,}|~{3,})", stripped)
        if fence:
            marker = fence.group(1)[0]
            if fence_marker is None:
                fence_marker = marker
            elif fence_marker == marker:
                fence_marker = None
            offset += len(line)
            continue

        if fence_marker is None:
            heading = re.match(r"^(#{1,4})\s+(.+?)\s*$", line.rstrip("\r\n"))
            if heading:
                matches.append(
                    {
                        "start": offset,
                        "end": offset + len(line.rstrip("\r\n")),
                        "level": len(heading.group(1)),
                        "heading": heading.group(2).strip(),
                    }
                )
        offset += len(line)

    return matches


def split_markdown(content: str) -> list[dict]:
    """Split Markdown into hierarchy-aware chunks without splitting code fences."""

    matches = _heading_matches(content)

    if not matches:
        return [
            {
                "id": "chunk_001",
                "heading": "Untitled",
                "level": 1,
                "chapter_path": [],
                "content": content.strip(),
                "content_type": "concept",
            }
        ]

    chunks: list[dict] = []
    stack: list[tuple[int, str]] = []  # (level, heading_text)

    for idx, match in enumerate(matches):
        raw_level = match["level"]
        heading_text = match["heading"]

        # Book conversions often promote "Listing X.Y" labels to H1. They are
        # examples belonging to the current section, not new top-level chapters.
        is_listing = bool(re.match(r"^Listing\s+[A-Z0-9]", heading_text, re.IGNORECASE))
        if is_listing:
            while stack and re.match(r"^Listing\s+[A-Z0-9]", stack[-1][1], re.IGNORECASE):
                stack.pop()
        level = min(stack[-1][0] + 1, 4) if is_listing and stack else raw_level

        # Determine content: from end of this heading line to start of next heading (or EOF)
        content_start = match["end"]
        content_end = matches[idx + 1]["start"] if idx + 1 < len(matches) else len(content)
        chunk_content = content[content_start:content_end].strip()

        # Maintain the ancestor stack: pop until top level < current level
        while stack and stack[-1][0] >= level:
            stack.pop()

        chapter_path = [h for _, h in stack]

        # Push current heading onto stack
        stack.append((level, heading_text))

        if not chunk_content:
            continue

        chunk_id = f"chunk_{len(chunks) + 1:03d}"
        chunks.append(
            {
                "id": chunk_id,
                "heading": heading_text,
                "level": level,
                "chapter_path": chapter_path,
                "content": chunk_content,
                "content_type": "concept",  # default, overwritten by annotation
            }
        )

    return chunks


def _reconstruct_markdown(chunks: list[dict]) -> str:
    """Reconstruct the Markdown stream represented by legacy chunks."""
    parts: list[str] = []
    for chunk in chunks:
        level = max(1, min(int(chunk.get("level", 1)), 4))
        heading = chunk.get("heading", "Untitled")
        body = chunk.get("content", "")
        parts.append(f"{'#' * level} {heading}\n\n{body}")
    return "\n\n".join(parts)


def repair_parsed_book(book_data: dict) -> dict:
    """Re-split legacy book data with the fence-aware hierarchy parser."""
    if book_data.get("parser_version", 1) >= 2:
        return book_data

    old_chunks = book_data.get("chunks", [])
    types_by_heading: dict[str, deque[str]] = defaultdict(deque)
    for chunk in old_chunks:
        types_by_heading[chunk.get("heading", "")].append(
            chunk.get("content_type", "concept")
        )

    repaired_chunks = split_markdown(_reconstruct_markdown(old_chunks))
    for chunk in repaired_chunks:
        known_types = types_by_heading.get(chunk["heading"])
        if known_types:
            chunk["content_type"] = known_types.popleft()
        elif chunk["heading"].lower().startswith("listing "):
            chunk["content_type"] = "example"
        if re.search(r"^\s*#\s*Listing\s+[A-Z0-9]", chunk["content"], re.MULTILINE | re.IGNORECASE):
            chunk["content_type"] = "example"

    return {
        **book_data,
        "parser_version": 2,
        "chunks": repaired_chunks,
    }


# ---------------------------------------------------------------------------
# Step 3: Annotate chunks via LLM
# ---------------------------------------------------------------------------

VALID_CONTENT_TYPES = {"concept", "procedure", "example", "troubleshooting", "reference"}


def annotate_chunks(chunks: list[dict]) -> list[dict]:
    """Call the LLM to classify each chunk's content type, batching by 20."""

    chunk_map: dict[str, dict] = {c["id"]: c for c in chunks}

    # Process in batches of 20
    batch_size = 20
    for start in range(0, len(chunks), batch_size):
        batch = chunks[start : start + batch_size]

        # Build text representation for the prompt
        lines: list[str] = []
        for c in batch:
            preview = c["content"][:200]
            lines.append(f"[{c['id']}] Heading: {c['heading']}\nContent preview: {preview}")

        chunks_text = "\n\n".join(lines)
        system_prompt, user_message = get_annotation_prompt(chunks_text)

        try:
            response = chat(
                messages=[{"role": "user", "content": user_message}],
                system_prompt=system_prompt,
            )

            # Try to extract JSON from the response
            # Strip markdown code fences if present
            cleaned = response.strip()
            if cleaned.startswith("```"):
                cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
                cleaned = re.sub(r"\s*```$", "", cleaned)

            annotations = json.loads(cleaned)

            for ann in annotations:
                cid = ann.get("chunk_id", "")
                ctype = ann.get("content_type", "concept")
                if cid in chunk_map and ctype in VALID_CONTENT_TYPES:
                    chunk_map[cid]["content_type"] = ctype

        except (json.JSONDecodeError, KeyError, TypeError):
            # On failure, leave defaults (concept) in place
            pass

    return chunks


# ---------------------------------------------------------------------------
# Step 4: Full parse pipeline
# ---------------------------------------------------------------------------

def _slugify(name: str) -> str:
    """Convert a name into a URL-friendly slug."""
    slug = name.lower()
    slug = re.sub(r"[^a-z0-9\s-]", "", slug)
    slug = re.sub(r"[\s]+", "-", slug).strip("-")
    return slug


def parse_book(name: str, content: str) -> dict:
    """Parse a markdown book: split, annotate, persist, and return result."""

    raw_chunks = split_markdown(content)
    typed_chunks = annotate_chunks(raw_chunks)

    book_id = _slugify(name)

    result = {
        "book_id": book_id,
        "title": name,
        "parser_version": 2,
        "chunks": typed_chunks,
    }

    # Persist to disk
    data_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "books")
    os.makedirs(data_dir, exist_ok=True)

    output_path = os.path.join(data_dir, f"{book_id}.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    return result
