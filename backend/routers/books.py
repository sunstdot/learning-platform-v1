import json
import os
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

from services.book_parser import parse_book
from github_fetcher import fetch_from_github

router = APIRouter()

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "books")


def load_book(book_id: str) -> dict:
    """Load a parsed book JSON from the data directory."""
    path = os.path.join(DATA_DIR, f"{book_id}.json")
    if not os.path.isfile(path):
        raise HTTPException(status_code=404, detail="Book not found")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


class ParseBookRequest(BaseModel):
    name: str
    content: str


@router.post("/api/parse-book")
async def api_parse_book(req: ParseBookRequest):
    result = parse_book(req.name, req.content)
    return result


@router.get("/api/books")
async def list_books():
    books = []
    if not os.path.isdir(DATA_DIR):
        return books
    for filename in os.listdir(DATA_DIR):
        if not filename.endswith(".json"):
            continue
        filepath = os.path.join(DATA_DIR, filename)
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            books.append(
                {
                    "book_id": data.get("book_id", filename[:-5]),
                    "title": data.get("title", ""),
                    "chunk_count": len(data.get("chunks", [])),
                }
            )
        except (json.JSONDecodeError, OSError):
            continue
    return books


@router.get("/api/books/{book_id}")
async def get_book(book_id: str):
    return load_book(book_id)


class GitHubScanRequest(BaseModel):
    url: str
    sub_path: Optional[str] = None


class GitHubParseRequest(BaseModel):
    repo_name: str
    files: list[dict]  # [{"path": "...", "content": "..."}]


@router.post("/api/github-scan")
async def api_github_scan(req: GitHubScanRequest):
    """Scan a GitHub repo and return list of markdown files with previews."""
    try:
        result = fetch_from_github(req.url)
        # Return file list with preview (first 200 chars) for UI selection
        file_list = []
        for f in result.get("files", []):
            content = f.get("content", "")
            file_list.append({
                "path": f["path"],
                "size": len(content),
                "preview": content[:200],
                "content": content,
            })
        return {
            "repo_name": result.get("repo_name", ""),
            "files": file_list,
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/api/github-parse")
async def api_github_parse(req: GitHubParseRequest):
    """Parse selected GitHub files into a book."""
    if not req.files:
        raise HTTPException(status_code=400, detail="No files selected")

    # Combine selected files into one markdown
    combined = ""
    for f in req.files:
        combined += f"# {f['path']}\n\n{f['content']}\n\n---\n\n"

    result = parse_book(req.repo_name, combined)
    return result
