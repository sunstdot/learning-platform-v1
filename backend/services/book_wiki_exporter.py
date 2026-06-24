# backend/services/book_wiki_exporter.py
import json
import os
import re
from pathlib import Path
from services.llm_client import query_deepseek_model

WIKI_BASE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "wiki")
BOOKS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "books")


def _slug(text: str) -> str:
    """Convert heading text to a safe filename slug."""
    text = re.sub(r"[^\w\s一-鿿]", "", text)
    text = re.sub(r"\s+", "-", text.strip())
    return text[:60] or "untitled"


def _clean_heading(heading: str) -> str:
    """Strip chapter numbers like '1.1 ' or '第二章 ' from headings."""
    heading = re.sub(r"^\d+(\.\d+)*[\s\.。]+", "", heading).strip()
    heading = re.sub(r"^第[一二三四五六七八九十百]+章[\s]*", "", heading).strip()
    return heading or "untitled"


def _extract_articles(chunks: list[dict]) -> list[dict]:
    """
    Return level-2+ chunks as candidate wiki articles.
    Each article: {title, slug, content, chapter}
    """
    articles = []
    seen_slugs: dict[str, int] = {}
    current_chapter = ""
    for chunk in chunks:
        try:
            level = chunk["level"]
            heading = chunk["heading"]
        except (KeyError, TypeError):
            continue  # skip malformed chunks
        if level == 1:
            current_chapter = _clean_heading(heading)
            continue
        content = chunk.get("content", "")
        if not content.strip():
            continue
        title = _clean_heading(heading)
        base_slug = _slug(title)
        if base_slug in seen_slugs:
            seen_slugs[base_slug] += 1
            slug = f"{base_slug}-{seen_slugs[base_slug]}"
        else:
            seen_slugs[base_slug] = 1
            slug = base_slug
        articles.append({
            "title": title,
            "slug": slug,
            "content": content,
            "chapter": current_chapter,
        })
    return articles


def _add_wikilinks_batch(articles: list[dict]) -> list[dict]:
    """
    Use LLM to insert [[wikilinks]] into each article's content.
    Sends articles in one prompt to minimise API calls.
    """
    all_titles = [a["title"] for a in articles]
    titles_list = "\n".join(f"- {t}" for t in all_titles)

    payload = [{"slug": a["slug"], "content": a["content"]} for a in articles]
    payload_str = json.dumps(payload, ensure_ascii=False)

    system_prompt = (
        "你是一个知识图谱构建助手。你的任务是在文章内容中插入 [[wikilinks]]，"
        "把出现的关键概念用双方括号包裹，但只能引用下面列表中已有的概念名称。\n\n"
        f"可引用的概念列表：\n{titles_list}\n\n"
        "规则：\n"
        "1. 每个概念在同一篇文章中只标记第一次出现。\n"
        "2. 双括号内用概念的原始名称，不要改动拼写。\n"
        "3. 只返回 JSON 数组，格式与输入相同：[{\"slug\": ..., \"content\": ...}]。\n"
        "4. 不要添加任何解释文字，不要输出 markdown 代码块。"
    )

    user_msg = f"请处理以下文章并添加 [[wikilinks]]：\n{payload_str}"

    result = query_deepseek_model(
        [{"role": "user", "content": user_msg}],
    )
    if not result or not result.get("content"):
        return articles  # fallback: return unchanged

    try:
        enriched = json.loads(result["content"])
        slug_to_content = {item["slug"]: item["content"] for item in enriched}
        for article in articles:
            if article["slug"] in slug_to_content:
                article["content"] = slug_to_content[article["slug"]]
    except (json.JSONDecodeError, KeyError):
        pass  # fallback: keep original content

    return articles


def _write_article(wiki_dir: str, article: dict) -> None:
    """Write a single wiki article .md file."""
    slug = article["slug"]
    path = os.path.join(wiki_dir, f"{slug}.md")
    # Guard against cross-session slug collisions not caught by _extract_articles
    if os.path.exists(path):
        counter = 2
        while os.path.exists(os.path.join(wiki_dir, f"{slug}-{counter}.md")):
            counter += 1
        path = os.path.join(wiki_dir, f"{slug}-{counter}.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"# {article['title']}\n\n")
        f.write(article["content"])
        f.write("\n")


def _write_index(wiki_dir: str, articles: list[dict]) -> None:
    """Write index.md with chapters as categories."""
    chapters: dict[str, list[dict]] = {}
    for a in articles:
        chapters.setdefault(a["chapter"], []).append(a)

    lines = ["# 知识索引\n"]
    for chapter, arts in chapters.items():
        lines.append(f"\n## {chapter}\n")
        for a in arts:
            lines.append(f"- [[{a['title']}]]\n")

    path = os.path.join(wiki_dir, "index.md")
    with open(path, "w", encoding="utf-8") as f:
        f.writelines(lines)


def export_book_to_wiki(book_id: str) -> str:
    """
    Convert a book JSON to Karpathy wiki format.
    Returns the absolute path to the wiki directory.
    """
    book_path = os.path.join(BOOKS_DIR, f"{book_id}.json")
    if not os.path.isfile(book_path):
        raise FileNotFoundError(f"Book not found: {book_id}")

    with open(book_path, "r", encoding="utf-8") as f:
        book = json.load(f)

    wiki_dir = os.path.join(WIKI_BASE, book_id)
    Path(wiki_dir).mkdir(parents=True, exist_ok=True)

    articles = _extract_articles(book.get("chunks", []))
    if not articles:
        raise ValueError("No content chunks found in book")

    # Process in batches of 20 to keep LLM prompt manageable
    BATCH = 20
    enriched: list[dict] = []
    for i in range(0, len(articles), BATCH):
        batch = articles[i : i + BATCH]
        enriched.extend(_add_wikilinks_batch(batch))

    for article in enriched:
        _write_article(wiki_dir, article)

    _write_index(wiki_dir, enriched)

    return wiki_dir


def get_graph_path(book_id: str) -> str:
    """Return expected path for the knowledge-graph.json after /understand-knowledge runs."""
    return os.path.join(WIKI_BASE, book_id, ".understand-anything", "knowledge-graph.json")


def wiki_dir_exists(book_id: str) -> bool:
    index_path = os.path.join(WIKI_BASE, book_id, "index.md")
    return os.path.isfile(index_path)


def graph_exists(book_id: str) -> bool:
    return os.path.isfile(get_graph_path(book_id))
