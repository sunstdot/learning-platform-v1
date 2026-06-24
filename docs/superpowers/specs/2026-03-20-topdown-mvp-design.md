# TopDown MVP Design Spec

## Overview
Task-driven learning assistant: user inputs a goal, AI orchestrates book knowledge into actionable steps with layered content retrieval.

## Tech Stack
- Frontend: React + Antd
- Backend: Python FastAPI, SSE streaming
- LLM: Kimi K2.5 via OpenAI-compatible SDK
- Storage: JSON files (no database for MVP)
- Book source: Markdown files

## Backend APIs

### POST /api/parse-book
Accepts md content, splits by heading hierarchy, LLM annotates each chunk with content type.
- Input: `{ name: string, content: string }` (raw md text)
- Processing: Split by `#/##/###` → preserve hierarchy → LLM batch-annotate types (concept/procedure/example/troubleshooting/reference)
- Output: `{ book_id, title, chunks: [{ id, heading, level, chapter_path, content, content_type }] }`
- Storage: Save as JSON file in `backend/data/books/`

### GET /api/books
Returns list of parsed books.
- Output: `[{ book_id, title, chunk_count }]`

### POST /api/generate-steps
Generates typed Step list from task goal + book table of contents.
- Input: `{ goal: string, book_id: string }`
- Processing: Extract TOC from book chunks → Prompt LLM with goal + TOC → generate Steps with type/objective/acceptance_criteria
- Output: SSE stream, final shape: `{ steps: [{ step_id, title, type, objective, prerequisites, acceptance_criteria }] }`
- Step types: setup | concept | coding | debugging | optimization

### POST /api/step-detail
Generates execution card data for a specific step.
- Input: `{ step: StepObject, book_id: string }`
- Processing:
  1. Filter book chunks by step type → recall priority mapping
  2. LLM Prompt: orchestrate into core/understand/extend layers
  3. LLM Prompt: generate knowledge points from selected materials
  4. Assemble execution card
- Output: SSE stream, final shape:
```json
{
  "execution_card": {
    "objective": "string",
    "prerequisites": ["string"],
    "action_steps": [{ "order": 1, "action": "string", "detail": "string" }],
    "acceptance_criteria": ["string"]
  },
  "tabs": {
    "essential_reading": [{ "title": "string", "content": "string", "why": "string" }],
    "commands": [{ "title": "string", "content": "string", "why": "string" }],
    "common_issues": [{ "title": "string", "content": "string", "why": "string" }]
  },
  "related_reading": {
    "must_read": [{ "chapter": "string", "title": "string", "why": "string" }],
    "optional": [{ "chapter": "string", "title": "string", "why": "string" }],
    "extend": [{ "chapter": "string", "title": "string", "why": "string" }]
  },
  "knowledge_points": {
    "must_know": [{ "name": "string", "brief": "string", "why_needed": "string" }],
    "will_encounter": [{ "name": "string", "brief": "string", "why_needed": "string" }],
    "error_reference": [{ "name": "string", "brief": "string", "why_needed": "string" }]
  }
}
```

## Step Type → Recall Priority

| Step Type | Core Layer Priority | Understand Layer | Extend Layer |
|-----------|-------------------|-----------------|--------------|
| setup | procedure, troubleshooting | concept | reference |
| concept | concept, example | procedure | reference |
| coding | example, procedure | concept | troubleshooting |
| debugging | troubleshooting | concept | example |
| optimization | concept, example | procedure | reference |

## Frontend Layout

Three-panel layout:
- **Left (240px)**: Step navigation (Antd Steps, vertical) with type badges
- **Center (flex)**: Execution card at top, Antd Tabs below (Essential Reading | Commands | Common Issues), Related Reading section at bottom
- **Right (300px)**: "What you need to know" panel with 3 collapsible groups (Must Know | Will Encounter | Error Reference)

## Book Parsing Pipeline

```
Raw MD → split by # headings → chunks with hierarchy metadata
  → LLM batch annotate content_type for each chunk
  → save as structured JSON
```

Each chunk:
```json
{
  "id": "ch1_s2_p3",
  "heading": "A.1.1 PyTorch Three Core Components",
  "level": 3,
  "chapter_path": ["Appendix A", "A.1 PyTorch Intro", "A.1.1 Three Core Components"],
  "content": "raw text...",
  "content_type": "concept"
}
```

## Key Prompts

3 core prompts:
1. **Task Decomposition**: role=teaching designer, input=goal+TOC, output=typed step list with acceptance criteria
2. **Content Orchestration**: role=teaching orchestrator, input=step+recalled chunks, output=core/understand/extend layers with "why recommended"
3. **Knowledge Extraction**: role=knowledge extractor, input=selected materials only, output=must_know/will_encounter/error_reference groups

## Out of Scope (MVP)
- External search (BraveSearch)
- Completion state tracking
- Dual mode (follow-along vs learning)
- User authentication
- Vector database
