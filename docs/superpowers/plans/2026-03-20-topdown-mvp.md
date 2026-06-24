# TopDown MVP Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a task-driven learning assistant where users input a goal, AI generates typed learning steps from a book, and each step shows an execution card with layered content.

**Architecture:** FastAPI backend with SSE streaming calls Kimi K2.5 (OpenAI-compatible) to parse books, generate steps, and orchestrate content. React+Antd frontend consumes SSE streams and renders a three-panel layout (step nav / execution card / knowledge panel).

**Tech Stack:** React, Antd, FastAPI, openai Python SDK, SSE (sse-starlette), JSON file storage

**Spec:** `docs/superpowers/specs/2026-03-20-topdown-mvp-design.md`

---

## File Structure

### Backend (`backend/`)

```
backend/
├── main.py                  # FastAPI app entry, CORS, mount routers
├── requirements.txt         # Dependencies
├── routers/
│   ├── books.py             # /api/parse-book, /api/books
│   └── steps.py             # /api/generate-steps, /api/step-detail
├── services/
│   ├── book_parser.py       # MD splitting by heading hierarchy
│   ├── llm_client.py        # OpenAI SDK wrapper for Kimi K2.5, streaming
│   ├── step_generator.py    # Step generation logic + prompts
│   └── step_detail.py       # Recall filtering + orchestration + knowledge extraction
├── prompts/
│   ├── task_decomposition.py    # Prompt for generating steps
│   ├── content_orchestration.py # Prompt for layered content recall
│   └── knowledge_extraction.py  # Prompt for knowledge point generation
├── models/
│   └── schemas.py           # Pydantic models for all data types
└── data/
    └── books/               # Parsed book JSON files stored here
```

### Frontend (`frontend/`)

```
frontend/
├── package.json
├── vite.config.js
├── index.html
├── src/
│   ├── main.jsx             # React entry
│   ├── App.jsx              # Root layout + routing
│   ├── App.css              # Global styles
│   ├── api/
│   │   └── client.js        # API calls + SSE stream helpers
│   ├── components/
│   │   ├── BookUpload.jsx       # Book upload/paste UI
│   │   ├── GoalInput.jsx        # Task goal input + generate button
│   │   ├── StepNavigation.jsx   # Left panel: step list with type badges
│   │   ├── ExecutionCard.jsx    # Center top: objective/actions/acceptance
│   │   ├── ContentTabs.jsx      # Center bottom: 3 tabs
│   │   ├── RelatedReading.jsx   # Related reading section
│   │   └── KnowledgePanel.jsx   # Right panel: 3 collapsible groups
│   └── pages/
│       └── LearningPage.jsx     # Main page composing all components
```

---

## Task 1: Backend Project Scaffold

**Files:**
- Create: `backend/main.py`
- Create: `backend/requirements.txt`
- Create: `backend/models/schemas.py`
- Create: `backend/services/llm_client.py`

- [ ] **Step 1: Create backend directory and requirements.txt**

```
backend/requirements.txt:
fastapi==0.115.0
uvicorn==0.30.0
sse-starlette==2.1.0
openai==1.40.0
pydantic==2.8.0
python-multipart==0.0.9
```

- [ ] **Step 2: Create Pydantic schemas**

Create `backend/models/__init__.py` (empty) and `backend/models/schemas.py` with all data models:
- `BookChunk`: id, heading, level, chapter_path, content, content_type
- `ParsedBook`: book_id, title, chunks list
- `Step`: step_id, title, type, objective, prerequisites, acceptance_criteria
- `ContentItem`: title, content, why, source_type
- `KnowledgePoint`: name, brief, why_needed
- `ExecutionCard`: objective, prerequisites, action_steps, acceptance_criteria
- `StepDetailResponse`: execution_card, tabs, related_reading, knowledge_points

Content types enum: concept, procedure, example, troubleshooting, reference
Step types enum: setup, concept, coding, debugging, optimization

- [ ] **Step 3: Create LLM client wrapper**

Create `backend/services/__init__.py` (empty) and `backend/services/llm_client.py`:
- Function `create_client()`: returns OpenAI client pointing to Kimi K2.5 endpoint
- Function `stream_chat(messages, system_prompt)`: yields SSE chunks from LLM
- Function `chat(messages, system_prompt)`: returns full response (non-streaming)
- Read API key from `OPENAI_API_KEY` env var, base_url from `OPENAI_BASE_URL` env var

- [ ] **Step 4: Create FastAPI app entry**

Create `backend/main.py`:
- FastAPI app with CORS middleware (allow localhost:5173)
- Health check at `/api/health`
- Router imports (placeholder, routers created in later tasks)

- [ ] **Step 5: Verify backend starts**

Run: `cd backend && pip install -r requirements.txt && python -m uvicorn main:app --reload --port 8000`
Expected: Server starts, `GET /api/health` returns `{"status": "ok"}`

---

## Task 2: Book Parser Service

**Files:**
- Create: `backend/services/book_parser.py`
- Create: `backend/prompts/__init__.py`
- Create: `backend/prompts/content_type_annotation.py`

- [ ] **Step 1: Implement MD splitter**

Create `backend/services/book_parser.py`:
- Function `split_markdown(content: str) -> list[dict]`: splits md by `#/##/###` headings
- Each chunk: `{ heading, level, chapter_path (list of ancestor headings), content (text under this heading until next same-or-higher-level heading) }`
- Assign sequential IDs like `chunk_001`, `chunk_002`

- [ ] **Step 2: Create content type annotation prompt**

Create `backend/prompts/content_type_annotation.py`:
- Prompt that takes a batch of chunks (heading + content preview) and returns content_type for each
- Types: concept, procedure, example, troubleshooting, reference
- Output format: JSON array of `{ chunk_id, content_type }`

- [ ] **Step 3: Add annotate function to book_parser**

In `backend/services/book_parser.py`, add:
- Function `annotate_chunks(chunks: list[dict], llm_client) -> list[BookChunk]`: calls LLM with batch prompt, parses response, returns typed chunks
- Batch in groups of 20 chunks to stay within context limits

- [ ] **Step 4: Add full parse pipeline function**

In `backend/services/book_parser.py`, add:
- Function `parse_book(name: str, content: str) -> ParsedBook`: orchestrates split → annotate → save JSON to `backend/data/books/{book_id}.json`
- Generate book_id from name (slugify)

---

## Task 3: Book Router (API Endpoints)

**Files:**
- Create: `backend/routers/__init__.py`
- Create: `backend/routers/books.py`
- Modify: `backend/main.py` (mount router)

- [ ] **Step 1: Create books router**

Create `backend/routers/books.py`:
- `POST /api/parse-book`: accepts `{ name, content }`, calls `parse_book()`, returns parsed book summary
- `GET /api/books`: scans `backend/data/books/` directory, returns list of `{ book_id, title, chunk_count }`
- `GET /api/books/{book_id}`: returns full parsed book JSON

- [ ] **Step 2: Mount router in main.py**

Add `app.include_router(books_router)` in `backend/main.py`

- [ ] **Step 3: Create data directory**

Create `backend/data/books/` directory (with `.gitkeep`)

- [ ] **Step 4: Test book parsing endpoint**

Prepare a small test md file (3-4 sections), POST to `/api/parse-book`, verify:
- Chunks are split correctly by heading
- chapter_path is populated
- content_type is annotated

---

## Task 4: Step Generation Service

**Files:**
- Create: `backend/prompts/task_decomposition.py`
- Create: `backend/services/step_generator.py`

- [ ] **Step 1: Create task decomposition prompt**

Create `backend/prompts/task_decomposition.py`:
- System prompt: "You are a teaching designer..."
- Takes: user goal + book table of contents (extracted from chunk headings)
- Output format: JSON array of Steps with step_id, title, type (setup|concept|coding|debugging|optimization), objective, prerequisites, acceptance_criteria
- Constraints: 10-15 steps, each 15-30 min, must have acceptance criteria, logical dependency order

- [ ] **Step 2: Implement step generator service**

Create `backend/services/step_generator.py`:
- Function `extract_toc(book: ParsedBook) -> str`: extracts table of contents from book chunks (heading + level)
- Function `generate_steps_stream(goal: str, book: ParsedBook)`: yields SSE events as LLM generates steps
  - First yields `{"event": "thinking", "data": "Analyzing goal..."}`
  - Then yields `{"event": "steps", "data": <full steps JSON>}` when complete
  - Uses streaming from LLM, accumulates full response, parses JSON at end

---

## Task 5: Step Detail Service (Core Logic)

**Files:**
- Create: `backend/services/step_detail.py`
- Create: `backend/prompts/content_orchestration.py`
- Create: `backend/prompts/knowledge_extraction.py`

- [ ] **Step 1: Create recall priority mapping**

In `backend/services/step_detail.py`:
- Dict `RECALL_PRIORITY` mapping step_type → { core: [content_types], understand: [content_types], extend: [content_types] }
- setup: core=[procedure, troubleshooting], understand=[concept], extend=[reference]
- concept: core=[concept, example], understand=[procedure], extend=[reference]
- coding: core=[example, procedure], understand=[concept], extend=[troubleshooting]
- debugging: core=[troubleshooting], understand=[concept], extend=[example]
- optimization: core=[concept, example], understand=[procedure], extend=[reference]

- [ ] **Step 2: Implement chunk filtering**

In `backend/services/step_detail.py`:
- Function `filter_chunks_by_priority(step: Step, chunks: list[BookChunk]) -> dict`:
  - For each layer (core/understand/extend), filter chunks whose content_type matches the priority list
  - Core: max 15 chunks, Understand: max 10, Extend: max 10
  - Return `{ "core": [...], "understand": [...], "extend": [...] }`

- [ ] **Step 3: Create content orchestration prompt**

Create `backend/prompts/content_orchestration.py`:
- Role: teaching orchestrator
- Input: step info + filtered chunks (with heading + content)
- Task: select best items for each layer, generate execution card
- Output JSON: execution_card + tabs + related_reading
- Constraints: core ≤5, understand ≤3, extend ≤3, each item has "why" explanation

- [ ] **Step 4: Create knowledge extraction prompt**

Create `backend/prompts/knowledge_extraction.py`:
- Role: knowledge extractor
- Input: selected materials from orchestration step
- Task: extract knowledge points ONLY from provided materials
- Output JSON: must_know / will_encounter / error_reference groups
- Each point: name, brief, why_needed

- [ ] **Step 5: Implement step detail streaming service**

In `backend/services/step_detail.py`:
- Function `generate_step_detail_stream(step: Step, book: ParsedBook)`:
  1. Filter chunks by priority
  2. Call orchestration prompt (streaming) → yield progress events
  3. Call knowledge extraction prompt → yield progress events
  4. Yield final assembled StepDetailResponse

---

## Task 6: Steps Router (API Endpoints)

**Files:**
- Create: `backend/routers/steps.py`
- Modify: `backend/main.py` (mount router)

- [ ] **Step 1: Create steps router**

Create `backend/routers/steps.py`:
- `POST /api/generate-steps`: accepts `{ goal, book_id }`, loads book from JSON, returns SSE stream from step_generator
- `POST /api/step-detail`: accepts `{ step, book_id }`, loads book, returns SSE stream from step_detail service
- Both endpoints use `EventSourceResponse` from sse-starlette

- [ ] **Step 2: Mount router in main.py**

Add `app.include_router(steps_router)` in `backend/main.py`

- [ ] **Step 3: Test full backend flow**

Manual test:
1. POST `/api/parse-book` with a sample md
2. GET `/api/books` to verify book saved
3. POST `/api/generate-steps` with a goal + book_id
4. POST `/api/step-detail` with a step + book_id
5. Verify SSE streaming works (events arrive progressively)

---

## Task 7: Frontend Project Scaffold

**Files:**
- Create: `frontend/` (Vite React project)
- Create: `frontend/src/api/client.js`
- Create: `frontend/src/App.jsx`
- Create: `frontend/src/App.css`

- [ ] **Step 1: Scaffold React project with Vite**

```bash
cd /Users/shitaosun/Project/AI-Resource/learning-platform-v1
npm create vite@latest frontend -- --template react
cd frontend
npm install antd @ant-design/icons
```

- [ ] **Step 2: Create API client with SSE helper**

Create `frontend/src/api/client.js`:
- `API_BASE = "http://localhost:8000"`
- Function `postJSON(path, body)`: standard fetch POST returning JSON
- Function `postSSE(path, body, onEvent)`: fetch POST with streaming reader, parses SSE events, calls `onEvent(eventType, data)` for each
- Function `fetchBooks()`: GET /api/books
- Function `parseBook(name, content)`: POST /api/parse-book
- Function `generateSteps(goal, bookId, onEvent)`: POST SSE /api/generate-steps
- Function `getStepDetail(step, bookId, onEvent)`: POST SSE /api/step-detail

- [ ] **Step 3: Set up App shell with Antd**

Create `frontend/src/App.jsx`:
- Import Antd ConfigProvider with Chinese locale
- Render `<LearningPage />` (placeholder for now)

Create `frontend/src/App.css`:
- Basic layout variables, three-panel flex layout classes

- [ ] **Step 4: Verify frontend starts**

Run: `cd frontend && npm run dev`
Expected: Vite dev server at localhost:5173, shows placeholder page

---

## Task 8: Book Upload Component

**Files:**
- Create: `frontend/src/components/BookUpload.jsx`

- [ ] **Step 1: Build BookUpload component**

Create `frontend/src/components/BookUpload.jsx`:
- Antd Modal with:
  - Input for book name
  - TextArea for pasting md content (or file upload via Antd Upload accepting .md files)
- On submit: calls `parseBook(name, content)`, shows loading spinner, closes on success
- Props: `open, onClose, onBookParsed`

---

## Task 9: Goal Input + Step Navigation Components

**Files:**
- Create: `frontend/src/components/GoalInput.jsx`
- Create: `frontend/src/components/StepNavigation.jsx`

- [ ] **Step 1: Build GoalInput component**

Create `frontend/src/components/GoalInput.jsx`:
- Antd Select for choosing a book (fetched from /api/books)
- Antd Input.TextArea for entering the task goal
- "Generate Plan" button (Antd Button, type primary)
- Loading state while steps are being generated (streaming)
- Props: `onStepsGenerated(steps)`, `books`

- [ ] **Step 2: Build StepNavigation component**

Create `frontend/src/components/StepNavigation.jsx`:
- Vertical list of steps (Antd Card or custom styled divs)
- Each step shows: number, title, type badge (Antd Tag with color per type)
  - setup=blue, concept=green, coding=purple, debugging=red, optimization=orange
- Click to select, highlight current step
- Props: `steps, currentStepId, onStepSelect`

---

## Task 10: Execution Card + Tabs + Related Reading

**Files:**
- Create: `frontend/src/components/ExecutionCard.jsx`
- Create: `frontend/src/components/ContentTabs.jsx`
- Create: `frontend/src/components/RelatedReading.jsx`

- [ ] **Step 1: Build ExecutionCard component**

Create `frontend/src/components/ExecutionCard.jsx`:
- Renders: objective (Antd Typography.Title), prerequisites (Antd Tag list), action_steps (numbered list with detail), acceptance_criteria (checklist style)
- Loading skeleton when data is streaming
- Props: `executionCard, loading`

- [ ] **Step 2: Build ContentTabs component**

Create `frontend/src/components/ContentTabs.jsx`:
- Antd Tabs with 3 panes: Essential Reading | Commands | Common Issues
- Each tab renders a list of ContentItems: title, content (with md rendering), "why" tag
- Props: `tabs, loading`

- [ ] **Step 3: Build RelatedReading component**

Create `frontend/src/components/RelatedReading.jsx`:
- Three sections: Must Read, Optional, Extended
- Each item: chapter reference + title + "why" explanation
- Antd Collapse or simple styled sections
- Props: `relatedReading`

---

## Task 11: Knowledge Panel Component

**Files:**
- Create: `frontend/src/components/KnowledgePanel.jsx`

- [ ] **Step 1: Build KnowledgePanel component**

Create `frontend/src/components/KnowledgePanel.jsx`:
- Title: "Complete this step you need to know"
- Antd Collapse with 3 panels:
  - Must Know (icon: exclamation-circle, red accent)
  - Will Encounter (icon: tool, blue accent)
  - Error Reference (icon: bug, orange accent)
- Each knowledge point: name (bold) + brief + "why needed" in muted text
- Props: `knowledgePoints, loading`

---

## Task 12: Main Learning Page (Compose Everything)

**Files:**
- Create: `frontend/src/pages/LearningPage.jsx`
- Modify: `frontend/src/App.jsx` (import LearningPage)

- [ ] **Step 1: Build LearningPage — state management + data flow**

Create `frontend/src/pages/LearningPage.jsx`:
- State: `books, steps, currentStep, stepDetail, loading states`
- On mount: fetch books
- Flow:
  1. User uploads book (BookUpload) or selects existing → GoalInput shows
  2. User enters goal + clicks Generate → SSE streams steps → StepNavigation populates
  3. User clicks a step → SSE streams step detail → ExecutionCard + ContentTabs + KnowledgePanel populate

- [ ] **Step 2: Build three-panel layout**

Layout structure:
```
┌─────────────────────────────────────────────────────────┐
│  Header: TopDown logo + GoalInput (inline)              │
├──────────┬──────────────────────────────┬───────────────┤
│ Left     │ Center                       │ Right         │
│ 240px    │ flex                         │ 300px         │
│          │                              │               │
│ StepNav  │ ExecutionCard                │ KnowledgePanel│
│          │ ContentTabs                  │               │
│          │ RelatedReading               │               │
└──────────┴──────────────────────────────┴───────────────┘
```

- Use Antd Layout (Sider + Content + Sider) or flexbox
- Left sider shows StepNavigation
- Center shows ExecutionCard → ContentTabs → RelatedReading (scrollable)
- Right sider shows KnowledgePanel
- Before steps generated: center shows welcome/empty state

- [ ] **Step 3: Wire up SSE data flow**

Connect all components:
- GoalInput.onGenerate → calls `generateSteps(goal, bookId, onEvent)` → updates steps state
- StepNavigation.onStepSelect → calls `getStepDetail(step, bookId, onEvent)` → updates stepDetail state
- Pass stepDetail sub-objects to ExecutionCard, ContentTabs, RelatedReading, KnowledgePanel

- [ ] **Step 4: Add loading states and empty states**

- Antd Skeleton for ExecutionCard/ContentTabs/KnowledgePanel while streaming
- Antd Empty for center panel when no step is selected
- Antd Spin overlay on StepNavigation while generating

---

## Task 13: End-to-End Integration Test

**Files:** No new files

- [ ] **Step 1: Prepare a test book**

Create a small md test file (excerpt from Build-A-Large-Language-Model or similar):
- 3-4 chapters with `#/##/###` headings
- Mix of concept, procedure, example, troubleshooting content
- Save as test fixture

- [ ] **Step 2: Full flow test**

1. Start backend: `cd backend && uvicorn main:app --reload --port 8000`
2. Start frontend: `cd frontend && npm run dev`
3. Open http://localhost:5173
4. Upload test md book → verify chunks parsed with types
5. Enter goal "Build a mini LLM from scratch" → verify steps generated with types
6. Click Step 1 → verify execution card renders with:
   - Correct objective and action steps (not concept explanations)
   - Tabs populated with relevant content
   - Knowledge points grouped by must_know / will_encounter / error_reference
   - "Why" explanations on each item

- [ ] **Step 3: Verify setup-type step gets correct content**

Click a setup-type step → verify:
- Core content is procedure + troubleshooting (NOT concept descriptions)
- Tab "Commands" has actionable commands
- Tab "Common Issues" has troubleshooting content
- Knowledge panel "Must Know" has operational knowledge

- [ ] **Step 4: Verify concept-type step gets different content**

Click a concept-type step → verify:
- Core content is concept explanations + examples
- Different from setup step content
- Knowledge panel focuses on understanding, not operations
