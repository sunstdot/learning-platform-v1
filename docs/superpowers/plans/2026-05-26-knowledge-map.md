# Knowledge Map Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a `/knowledge-map/:bookId` route that exports a book's content to Karpathy wiki format, then lets the user run `/understand-knowledge` via CLI to generate an interactive concept graph rendered with React Flow.

**Architecture:** Backend exports book JSON chunks to `.md` wiki files (one per section) with `[[wikilinks]]`, then serves the resulting `knowledge-graph.json` produced by the user running `claude -p "/understand-knowledge <dir>"`. Frontend has a new page that shows export/CLI instructions when the graph isn't ready, and renders the graph with React Flow when it is.

**Tech Stack:** FastAPI (Python), React 19, @xyflow/react, react-router-dom, Ant Design

---

## File Map

**Create:**
- `backend/services/book_wiki_exporter.py` — converts book JSON → Karpathy wiki format
- `backend/routers/knowledge_map.py` — API routes for export, status, graph data
- `frontend/src/pages/KnowledgeMapPage.jsx` — new page with setup flow + React Flow graph

**Modify:**
- `backend/main.py` — add knowledge_map router
- `frontend/src/App.jsx` — add react-router-dom + `/knowledge-map/:bookId` route
- `frontend/src/api/client.js` — add knowledge map API helpers
- `frontend/src/pages/LearningPage.jsx` — add "查看概念图谱" nav link

---

## Task 1: Book Wiki Exporter

**Files:**
- Create: `backend/services/book_wiki_exporter.py`

- [ ] **Step 1: Create the exporter with article generation**

```python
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
    text = re.sub(r"[^\w\s一-鿿-]", "", text)
    text = re.sub(r"\s+", "-", text.strip())
    return text[:60] or "untitled"


def _clean_heading(heading: str) -> str:
    """Strip chapter numbers like '1.1 ' or '第二章 ' from headings."""
    heading = re.sub(r"^\d+(\.\d+)*[\s\.。]+", "", heading).strip()
    heading = re.sub(r"^第[一二三四五六七八九十百]+章[\s]*", "", heading).strip()
    return heading or heading


def _extract_articles(chunks: list[dict]) -> list[dict]:
    """
    Return level-2+ chunks as candidate wiki articles.
    Each article: {title, slug, content, chapter}
    """
    articles = []
    current_chapter = ""
    for chunk in chunks:
        if chunk["level"] == 1:
            current_chapter = _clean_heading(chunk["heading"])
            continue
        if not chunk.get("content", "").strip():
            continue
        title = _clean_heading(chunk["heading"])
        articles.append({
            "title": title,
            "slug": _slug(title),
            "content": chunk["content"],
            "chapter": current_chapter,
        })
    return articles


def _add_wikilinks_batch(articles: list[dict]) -> list[dict]:
    """
    Use LLM to insert [[wikilinks]] into each article's content.
    Sends all articles in one prompt to minimise API calls.
    """
    all_titles = [a["title"] for a in articles]
    titles_list = "\n".join(f"- {t}" for t in all_titles)

    # Build a compact JSON payload for the LLM
    payload = [{"slug": a["slug"], "content": a["content"][:800]} for a in articles]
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
        model="",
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
    path = os.path.join(wiki_dir, f"{article['slug']}.md")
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
```

- [ ] **Step 2: Verify the module imports cleanly**

```bash
cd /Users/shitaosun/Project/AI-Personal/learning-platform-v1/backend
source venv/bin/activate
python -c "from services.book_wiki_exporter import export_book_to_wiki; print('OK')"
```

Expected: `OK`

- [ ] **Step 3: Commit**

```bash
git add backend/services/book_wiki_exporter.py
git commit -m "feat: add book wiki exporter service for understand-knowledge integration"
```

---

## Task 2: Knowledge Map Router

**Files:**
- Create: `backend/routers/knowledge_map.py`

- [ ] **Step 1: Create the router**

```python
# backend/routers/knowledge_map.py
import json
import os
from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel

from services.book_wiki_exporter import (
    export_book_to_wiki,
    wiki_dir_exists,
    graph_exists,
    get_graph_path,
    WIKI_BASE,
)

router = APIRouter()

# Track in-progress exports to avoid double-running
_exporting: set[str] = set()


class ExportStatus(BaseModel):
    wiki_exported: bool
    graph_ready: bool
    wiki_dir: str
    graph_path: str
    cli_command: str


@router.get("/api/knowledge-map/{book_id}/status")
async def get_status(book_id: str) -> ExportStatus:
    wiki_dir = os.path.join(WIKI_BASE, book_id)
    graph_path = get_graph_path(book_id)
    cli_command = f'claude -p "/understand-knowledge {wiki_dir} --language zh"'
    return ExportStatus(
        wiki_exported=wiki_dir_exists(book_id),
        graph_ready=graph_exists(book_id),
        wiki_dir=wiki_dir,
        graph_path=graph_path,
        cli_command=cli_command,
    )


@router.post("/api/knowledge-map/{book_id}/export")
async def export_wiki(book_id: str, background_tasks: BackgroundTasks):
    """Export book to wiki format. Runs in background to avoid request timeout."""
    if book_id in _exporting:
        return {"status": "already_running"}

    def _run():
        _exporting.add(book_id)
        try:
            export_book_to_wiki(book_id)
        finally:
            _exporting.discard(book_id)

    background_tasks.add_task(_run)
    return {"status": "started"}


@router.get("/api/knowledge-map/{book_id}/export-progress")
async def export_progress(book_id: str):
    """Poll whether export is complete."""
    return {
        "running": book_id in _exporting,
        "done": wiki_dir_exists(book_id),
    }


@router.get("/api/knowledge-map/{book_id}/graph")
async def get_graph(book_id: str):
    """Return the knowledge-graph.json content produced by /understand-knowledge."""
    if not graph_exists(book_id):
        raise HTTPException(
            status_code=404,
            detail="Graph not found. Run /understand-knowledge first.",
        )
    graph_path = get_graph_path(book_id)
    with open(graph_path, "r", encoding="utf-8") as f:
        return json.load(f)
```

- [ ] **Step 2: Verify the router imports cleanly**

```bash
cd /Users/shitaosun/Project/AI-Personal/learning-platform-v1/backend
source venv/bin/activate
python -c "from routers.knowledge_map import router; print('OK')"
```

Expected: `OK`

- [ ] **Step 3: Commit**

```bash
git add backend/routers/knowledge_map.py
git commit -m "feat: add knowledge map router (export, status, graph endpoints)"
```

---

## Task 3: Wire Router into main.py

**Files:**
- Modify: `backend/main.py`

- [ ] **Step 1: Add the router import and registration**

In `backend/main.py`, after the existing router imports, add:

```python
from routers.knowledge_map import router as knowledge_map_router

app.include_router(knowledge_map_router)
```

The file should look like:

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="TopDown API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5174", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from routers.books import router as books_router
from routers.steps import router as steps_router
from routers.cache import router as cache_router
from routers.knowledge_map import router as knowledge_map_router

app.include_router(books_router)
app.include_router(steps_router)
app.include_router(cache_router)
app.include_router(knowledge_map_router)


@app.get("/api/health")
async def health_check():
    return {"status": "ok"}
```

- [ ] **Step 2: Start the backend and verify the new endpoints appear**

```bash
cd /Users/shitaosun/Project/AI-Personal/learning-platform-v1/backend
source venv/bin/activate
uvicorn main:app --port 8002 --reload &
sleep 2
curl -s http://localhost:8002/api/knowledge-map/build-a-large-language-model-cn/status | python3 -m json.tool
```

Expected: JSON with `wiki_exported`, `graph_ready`, `wiki_dir`, `cli_command` fields.

- [ ] **Step 3: Commit**

```bash
git add backend/main.py
git commit -m "feat: register knowledge map router in main app"
```

---

## Task 4: Frontend — Install Dependencies and Add Routing

**Files:**
- Modify: `frontend/package.json` (via npm install)
- Modify: `frontend/src/App.jsx`

- [ ] **Step 1: Install react-router-dom and @xyflow/react**

```bash
cd /Users/shitaosun/Project/AI-Personal/learning-platform-v1/frontend
npm install react-router-dom @xyflow/react
```

Expected: packages added to `node_modules/`, `package.json` updated.

- [ ] **Step 2: Update App.jsx to add routing**

Replace the entire content of `frontend/src/App.jsx`:

```jsx
import { BrowserRouter, Routes, Route } from "react-router-dom";
import { ConfigProvider } from "antd";
import zhCN from "antd/locale/zh_CN";
import LearningPage from "./pages/LearningPage";
import KnowledgeMapPage from "./pages/KnowledgeMapPage";
import "./App.css";

function App() {
  return (
    <ConfigProvider locale={zhCN}>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<LearningPage />} />
          <Route path="/knowledge-map/:bookId" element={<KnowledgeMapPage />} />
        </Routes>
      </BrowserRouter>
    </ConfigProvider>
  );
}

export default App;
```

- [ ] **Step 3: Verify frontend starts without errors**

```bash
cd /Users/shitaosun/Project/AI-Personal/learning-platform-v1/frontend
npm run dev
```

Open http://localhost:5173 — the learning page should still work as before.

- [ ] **Step 4: Commit**

```bash
git add frontend/package.json frontend/package-lock.json frontend/src/App.jsx
git commit -m "feat: add react-router-dom routing and xyflow dependency"
```

---

## Task 5: Add API Helpers to client.js

**Files:**
- Modify: `frontend/src/api/client.js`

- [ ] **Step 1: Add knowledge map API functions**

Append to the end of `frontend/src/api/client.js`:

```js
export async function getKnowledgeMapStatus(bookId) {
  const res = await fetch(`${API_BASE}/api/knowledge-map/${bookId}/status`);
  if (!res.ok) throw new Error(`Status check failed: ${res.status}`);
  return res.json();
}

export async function exportBookWiki(bookId) {
  return postJSON(`/api/knowledge-map/${bookId}/export`, {});
}

export async function getExportProgress(bookId) {
  const res = await fetch(`${API_BASE}/api/knowledge-map/${bookId}/export-progress`);
  if (!res.ok) throw new Error(`Progress check failed: ${res.status}`);
  return res.json();
}

export async function getKnowledgeGraph(bookId) {
  const res = await fetch(`${API_BASE}/api/knowledge-map/${bookId}/graph`);
  if (!res.ok) throw new Error(`Graph fetch failed: ${res.status}`);
  return res.json();
}
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/api/client.js
git commit -m "feat: add knowledge map API helpers to client.js"
```

---

## Task 6: KnowledgeMapPage — Setup Flow

**Files:**
- Create: `frontend/src/pages/KnowledgeMapPage.jsx`

- [ ] **Step 1: Create the page with three states: not-exported, exported-no-graph, graph-ready**

```jsx
// frontend/src/pages/KnowledgeMapPage.jsx
import { useEffect, useState, useCallback } from "react";
import { useParams, Link } from "react-router-dom";
import { Button, Steps, Typography, Alert, Spin, message } from "antd";
import {
  ExportOutlined,
  ThunderboltOutlined,
  BarChartOutlined,
  ArrowLeftOutlined,
  CopyOutlined,
  CheckCircleOutlined,
  LoadingOutlined,
} from "@ant-design/icons";
import {
  getKnowledgeMapStatus,
  exportBookWiki,
  getExportProgress,
  getKnowledgeGraph,
} from "../api/client";
import KnowledgeGraph from "../components/KnowledgeGraph";

const { Title, Text, Paragraph } = Typography;

const STATUS = {
  LOADING: "loading",
  NEED_EXPORT: "need_export",
  EXPORTING: "exporting",
  NEED_UNDERSTAND: "need_understand",
  READY: "ready",
};

export default function KnowledgeMapPage() {
  const { bookId } = useParams();
  const [status, setStatus] = useState(STATUS.LOADING);
  const [cliCommand, setCliCommand] = useState("");
  const [graph, setGraph] = useState(null);
  const [polling, setPolling] = useState(false);

  const checkStatus = useCallback(async () => {
    try {
      const s = await getKnowledgeMapStatus(bookId);
      setCliCommand(s.cli_command);
      if (s.graph_ready) {
        const g = await getKnowledgeGraph(bookId);
        setGraph(g);
        setStatus(STATUS.READY);
      } else if (s.wiki_exported) {
        setStatus(STATUS.NEED_UNDERSTAND);
      } else {
        setStatus(STATUS.NEED_EXPORT);
      }
    } catch {
      setStatus(STATUS.NEED_EXPORT);
    }
  }, [bookId]);

  useEffect(() => {
    checkStatus();
  }, [checkStatus]);

  // Poll export progress
  useEffect(() => {
    if (status !== STATUS.EXPORTING) return;
    const id = setInterval(async () => {
      try {
        const { running, done } = await getExportProgress(bookId);
        if (done && !running) {
          clearInterval(id);
          setPolling(false);
          await checkStatus();
        }
      } catch {
        clearInterval(id);
      }
    }, 3000);
    setPolling(true);
    return () => clearInterval(id);
  }, [status, bookId, checkStatus]);

  const handleExport = async () => {
    setStatus(STATUS.EXPORTING);
    try {
      await exportBookWiki(bookId);
    } catch (e) {
      message.error("导出失败: " + e.message);
      setStatus(STATUS.NEED_EXPORT);
    }
  };

  const copyCommand = () => {
    navigator.clipboard.writeText(cliCommand);
    message.success("命令已复制");
  };

  const currentStep =
    status === STATUS.NEED_EXPORT || status === STATUS.EXPORTING
      ? 0
      : status === STATUS.NEED_UNDERSTAND
      ? 1
      : 2;

  if (status === STATUS.LOADING) {
    return (
      <div style={{ display: "flex", justifyContent: "center", padding: 80 }}>
        <Spin size="large" tip="检查图谱状态..." />
      </div>
    );
  }

  if (status === STATUS.READY) {
    return (
      <div style={{ height: "100vh", display: "flex", flexDirection: "column" }}>
        <div
          style={{
            padding: "12px 20px",
            borderBottom: "1px solid #f0f0f0",
            display: "flex",
            alignItems: "center",
            gap: 16,
            background: "#fff",
          }}
        >
          <Link to="/">
            <Button icon={<ArrowLeftOutlined />} size="small">
              返回学习
            </Button>
          </Link>
          <Title level={5} style={{ margin: 0 }}>
            概念知识图谱
          </Title>
          <Button
            size="small"
            icon={<CheckCircleOutlined style={{ color: "#52c41a" }} />}
            onClick={checkStatus}
          >
            刷新图谱
          </Button>
        </div>
        <div style={{ flex: 1, overflow: "hidden" }}>
          <KnowledgeGraph graph={graph} />
        </div>
      </div>
    );
  }

  return (
    <div style={{ maxWidth: 700, margin: "60px auto", padding: "0 24px" }}>
      <Link to="/">
        <Button icon={<ArrowLeftOutlined />} style={{ marginBottom: 32 }}>
          返回学习
        </Button>
      </Link>

      <Title level={3}>生成概念知识图谱</Title>
      <Paragraph type="secondary" style={{ marginBottom: 40 }}>
        通过 Understand-Anything 分析书本内容，生成交互式知识图谱，帮助你理解整本书的概念体系。
      </Paragraph>

      <Steps
        current={currentStep}
        style={{ marginBottom: 40 }}
        items={[
          {
            title: "导出 Wiki",
            icon:
              status === STATUS.EXPORTING ? (
                <LoadingOutlined />
              ) : (
                <ExportOutlined />
              ),
            description: "将书本内容转为知识库格式",
          },
          {
            title: "运行分析",
            icon: <ThunderboltOutlined />,
            description: "在终端执行一条命令",
          },
          {
            title: "查看图谱",
            icon: <BarChartOutlined />,
            description: "交互式概念网络",
          },
        ]}
      />

      {(status === STATUS.NEED_EXPORT || status === STATUS.EXPORTING) && (
        <div>
          <Alert
            type="info"
            showIcon
            message="第一步：导出书本内容为知识库格式"
            description="系统会把书的每个章节转成带概念链接的 Markdown 文件，这是 Understand-Anything 分析的输入。"
            style={{ marginBottom: 24 }}
          />
          <Button
            type="primary"
            size="large"
            icon={
              status === STATUS.EXPORTING ? (
                <LoadingOutlined />
              ) : (
                <ExportOutlined />
              )
            }
            loading={status === STATUS.EXPORTING}
            onClick={handleExport}
            disabled={status === STATUS.EXPORTING}
          >
            {status === STATUS.EXPORTING ? "正在导出（需 1-2 分钟）..." : "开始导出 Wiki"}
          </Button>
        </div>
      )}

      {status === STATUS.NEED_UNDERSTAND && (
        <div>
          <Alert
            type="success"
            showIcon
            message="Wiki 导出完成！"
            description="现在在你的终端运行以下命令，让 Understand-Anything 分析书本的知识结构。"
            style={{ marginBottom: 24 }}
          />
          <div
            style={{
              background: "#1e1e1e",
              borderRadius: 8,
              padding: "16px 20px",
              marginBottom: 16,
              display: "flex",
              alignItems: "center",
              gap: 12,
            }}
          >
            <Text
              style={{
                flex: 1,
                fontFamily: "monospace",
                fontSize: 13,
                color: "#d4d4d4",
                wordBreak: "break-all",
              }}
            >
              {cliCommand}
            </Text>
            <Button
              icon={<CopyOutlined />}
              onClick={copyCommand}
              style={{ flexShrink: 0, color: "#888" }}
              type="text"
            >
              复制
            </Button>
          </div>
          <Alert
            type="warning"
            message="需要 Claude Code CLI（claude 命令），分析过程约 3-5 分钟。完成后点击下方按钮。"
            style={{ marginBottom: 24 }}
          />
          <Button type="primary" onClick={checkStatus}>
            我已运行完毕，刷新状态
          </Button>
        </div>
      )}
    </div>
  );
}
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/pages/KnowledgeMapPage.jsx
git commit -m "feat: add KnowledgeMapPage with export and CLI instruction flow"
```

---

## Task 7: KnowledgeGraph Component with React Flow

**Files:**
- Create: `frontend/src/components/KnowledgeGraph.jsx`

- [ ] **Step 1: Create the React Flow graph component**

```jsx
// frontend/src/components/KnowledgeGraph.jsx
import { useMemo, useCallback } from "react";
import {
  ReactFlow,
  MiniMap,
  Controls,
  Background,
  BackgroundVariant,
  useNodesState,
  useEdgesState,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { Tag, Typography } from "antd";

const { Text } = Typography;

const NODE_COLORS = {
  article: "#e6f4ff",
  topic: "#f6ffed",
  source: "#fff7e6",
  concept: "#f9f0ff",
  file: "#e6f4ff",
};

const NODE_BORDER = {
  article: "#91caff",
  topic: "#95de64",
  source: "#ffc069",
  concept: "#d3adf7",
  file: "#91caff",
};

function ArticleNode({ data }) {
  return (
    <div
      style={{
        background: NODE_COLORS[data.type] || "#f5f5f5",
        border: `1.5px solid ${NODE_BORDER[data.type] || "#d9d9d9"}`,
        borderRadius: 8,
        padding: "10px 14px",
        minWidth: 160,
        maxWidth: 220,
        boxShadow: "0 1px 4px rgba(0,0,0,0.08)",
        cursor: "pointer",
      }}
    >
      <Text
        strong
        style={{ fontSize: 12.5, display: "block", marginBottom: 4, lineHeight: 1.4 }}
      >
        {data.label}
      </Text>
      {data.summary && (
        <Text
          style={{
            fontSize: 11,
            color: "#666",
            display: "block",
            lineHeight: 1.5,
            marginBottom: 6,
          }}
        >
          {data.summary.slice(0, 80)}
          {data.summary.length > 80 ? "…" : ""}
        </Text>
      )}
      {data.tags?.length > 0 && (
        <div style={{ display: "flex", flexWrap: "wrap", gap: 3 }}>
          {data.tags.slice(0, 3).map((t) => (
            <Tag key={t} style={{ fontSize: 10, margin: 0, padding: "0 4px" }}>
              {t}
            </Tag>
          ))}
        </div>
      )}
    </div>
  );
}

const nodeTypes = { article: ArticleNode };

function buildNodesAndEdges(graph) {
  if (!graph?.nodes?.length) return { nodes: [], edges: [] };

  const COLS = 5;
  const COL_GAP = 280;
  const ROW_GAP = 180;

  // Group by layer
  const layerMap = {};
  (graph.layers || []).forEach((layer) => {
    layer.nodeIds.forEach((nid) => {
      layerMap[nid] = layer.name;
    });
  });

  // Sort nodes: put topic/concept nodes first as anchors
  const sorted = [...graph.nodes].sort((a, b) => {
    const order = { topic: 0, concept: 1, article: 2, file: 2, source: 3 };
    return (order[a.type] ?? 9) - (order[b.type] ?? 9);
  });

  // Build RF nodes with a simple grid layout
  const rfNodes = sorted.map((n, i) => ({
    id: n.id,
    type: "article",
    position: {
      x: (i % COLS) * COL_GAP,
      y: Math.floor(i / COLS) * ROW_GAP,
    },
    data: {
      label: n.name,
      summary: n.summary || "",
      tags: n.tags || [],
      type: n.type,
    },
  }));

  // Build RF edges — limit to 120 to avoid visual clutter
  const rfEdges = (graph.edges || []).slice(0, 120).map((e, i) => ({
    id: `e-${i}`,
    source: e.source,
    target: e.target,
    label: e.type,
    type: "default",
    style: { stroke: "#b0b0b0", strokeWidth: 1 },
    labelStyle: { fontSize: 9, fill: "#aaa" },
    animated: e.type === "related",
  }));

  return { nodes: rfNodes, edges: rfEdges };
}

export default function KnowledgeGraph({ graph }) {
  const { nodes: initNodes, edges: initEdges } = useMemo(
    () => buildNodesAndEdges(graph),
    [graph]
  );

  const [nodes, , onNodesChange] = useNodesState(initNodes);
  const [edges, , onEdgesChange] = useEdgesState(initEdges);

  const onNodeClick = useCallback((_, node) => {
    console.log("Node clicked:", node.data);
  }, []);

  if (!graph?.nodes?.length) {
    return (
      <div style={{ padding: 40, textAlign: "center", color: "#999" }}>
        图谱数据为空
      </div>
    );
  }

  return (
    <ReactFlow
      nodes={nodes}
      edges={edges}
      nodeTypes={nodeTypes}
      onNodesChange={onNodesChange}
      onEdgesChange={onEdgesChange}
      onNodeClick={onNodeClick}
      fitView
      fitViewOptions={{ padding: 0.15 }}
      minZoom={0.2}
      maxZoom={2}
    >
      <Controls />
      <MiniMap
        nodeColor={(n) => NODE_COLORS[n.data?.type] || "#eee"}
        style={{ background: "#fafafa" }}
      />
      <Background variant={BackgroundVariant.Dots} gap={20} size={1} color="#e0e0e0" />
    </ReactFlow>
  );
}
```

- [ ] **Step 2: Start frontend and navigate to a knowledge map URL to test the empty-state UI**

```bash
cd /Users/shitaosun/Project/AI-Personal/learning-platform-v1/frontend
npm run dev
```

Open: `http://localhost:5173/knowledge-map/build-a-large-language-model-cn`

Expected: The setup wizard page with Steps component and "开始导出 Wiki" button.

- [ ] **Step 3: Commit**

```bash
git add frontend/src/components/KnowledgeGraph.jsx
git commit -m "feat: add KnowledgeGraph React Flow component"
```

---

## Task 8: Add Nav Link from Learning Page

**Files:**
- Modify: `frontend/src/pages/LearningPage.jsx`

- [ ] **Step 1: Find the book selection area in LearningPage.jsx and add a link**

Read `frontend/src/pages/LearningPage.jsx` to find where `selectedBook` / `book_id` is stored, then add a Link after the book title display. Look for a section like:

```jsx
// wherever selectedBook.book_id is accessible, add:
import { Link } from "react-router-dom";

// near the book title or toolbar, add:
{selectedBook && (
  <Link to={`/knowledge-map/${selectedBook.book_id}`}>
    <Button icon={<BarChartOutlined />} size="small">
      概念图谱
    </Button>
  </Link>
)}
```

You must read the file first to find the exact insertion point before editing.

- [ ] **Step 2: Verify the button appears and clicking it routes to /knowledge-map/:bookId**

In the browser, open the learning page, select a book, and click the "概念图谱" button.

Expected: navigates to `/knowledge-map/build-a-large-language-model-cn` and shows the setup page.

- [ ] **Step 3: Commit**

```bash
git add frontend/src/pages/LearningPage.jsx
git commit -m "feat: add concept map nav link to learning page"
```

---

## Self-Review

**Spec coverage check:**
- ✅ Book JSON → wiki export (`book_wiki_exporter.py`, Task 1)
- ✅ CLI command displayed with copy button (Task 6)
- ✅ Poll export progress with 3-second intervals (Task 6)
- ✅ Serve graph JSON from API (Task 2)
- ✅ React Flow graph rendering (Task 7)
- ✅ Independent `/knowledge-map/:bookId` route (Task 4)
- ✅ Nav link from learning page (Task 8)
- ✅ `--language zh` flag in CLI command for Chinese output

**Placeholder check:** No TBDs or incomplete steps found.

**Type consistency check:**
- `getKnowledgeMapStatus` → returns `ExportStatus` shape → `KnowledgeMapPage` reads `s.wiki_exported`, `s.graph_ready`, `s.cli_command` ✅
- `getKnowledgeGraph` → returns graph JSON → `KnowledgeGraph` reads `graph.nodes`, `graph.edges`, `graph.layers` ✅
- `exportBookWiki` / `getExportProgress` → `KnowledgeMapPage` polls `running` / `done` ✅
