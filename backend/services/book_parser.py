import json
import os
import re

from prompts.content_type_annotation import get_annotation_prompt
from services.llm_client import chat


# ---------------------------------------------------------------------------
# Step 1: Markdown splitter
# ---------------------------------------------------------------------------

def split_markdown(content: str) -> list[dict]:
    """Split markdown content by headings (# through ####) into chunks.

    Every chunk also records where it sits in the source markdown. Line numbers
    are 1-based and inclusive: ``start_line`` is the heading line, ``end_line``
    is the line before the next heading (the last non-blank line for the final
    chunk), and ``content_start_line`` / ``content_end_line`` delimit the body
    without the heading and without trailing blank lines.
    """

    heading_pattern = re.compile(r"^(#{1,4})\s+(.+)$", re.MULTILINE)
    matches = list(heading_pattern.finditer(content))

    if not matches:
        total_lines = len(content.splitlines()) or 1
        return [
            {
                "id": "chunk_001",
                "heading": "Untitled",
                "level": 1,
                "chapter_path": [],
                "content": content.strip(),
                "content_type": "concept",
                "start_line": 1,
                "end_line": total_lines,
                "content_start_line": 1,
                "content_end_line": total_lines,
            }
        ]

    chunks: list[dict] = []
    stack: list[tuple[int, str]] = []  # (level, heading_text)

    for idx, match in enumerate(matches):
        level = len(match.group(1))
        heading_text = match.group(2).strip()

        # Determine content: from end of this heading line to start of next heading (or EOF)
        content_start = match.end()
        content_end = matches[idx + 1].start() if idx + 1 < len(matches) else len(content)
        chunk_content = content[content_start:content_end].strip()

        heading_line = content.count("\n", 0, match.start()) + 1
        content_start_line = heading_line + 1

        # The body ends at the last non-whitespace character before the next heading.
        last_char = content_end
        while last_char > content_start and content[last_char - 1] in " \t\r\n":
            last_char -= 1
        content_end_line = (
            content.count("\n", 0, last_char) + 1 if last_char > content_start else content_start_line
        )

        # The chunk spans up to the line before the next heading; the final chunk
        # ends on its last non-blank line rather than after a trailing newline.
        if idx + 1 < len(matches):
            end_line = content.count("\n", 0, matches[idx + 1].start())
        else:
            end_line = content_end_line

        # Maintain the ancestor stack: pop until top level < current level
        while stack and stack[-1][0] >= level:
            stack.pop()

        chapter_path = [h for _, h in stack]

        # Push current heading onto stack
        stack.append((level, heading_text))

        chunk_id = f"chunk_{idx + 1:03d}"
        chunks.append(
            {
                "id": chunk_id,
                "heading": heading_text,
                "level": level,
                "chapter_path": chapter_path,
                "content": chunk_content,
                "content_type": "concept",  # default, overwritten by annotation
                "start_line": heading_line,
                "end_line": end_line,
                "content_start_line": content_start_line,
                "content_end_line": content_end_line,
            }
        )

    return chunks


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
        "chunks": typed_chunks,
    }

    # Persist to disk
    data_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "books")
    os.makedirs(data_dir, exist_ok=True)

    output_path = os.path.join(data_dir, f"{book_id}.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    return result
