from enum import Enum
from typing import Optional

from pydantic import BaseModel


class ContentType(str, Enum):
    concept = "concept"
    procedure = "procedure"
    example = "example"
    troubleshooting = "troubleshooting"
    reference = "reference"


class StepType(str, Enum):
    setup = "setup"
    concept = "concept"
    coding = "coding"
    debugging = "debugging"
    optimization = "optimization"


# --- Book parsing models ---


class BookChunk(BaseModel):
    id: str
    heading: str
    level: int
    chapter_path: list[str]
    content: str
    content_type: ContentType


class ParsedBook(BaseModel):
    book_id: str
    title: str
    chunks: list[BookChunk]


# --- Step / learning path models ---


class Step(BaseModel):
    step_id: str
    title: str
    type: StepType
    objective: str
    prerequisites: list[str]
    acceptance_criteria: list[str]


# --- Step detail response models ---


class ContentItem(BaseModel):
    title: str
    content: str
    why: str
    source_type: Optional[ContentType] = None


class KnowledgePoint(BaseModel):
    name: str
    brief: str
    why_needed: str


class ActionStep(BaseModel):
    order: int
    action: str
    detail: str


class ExecutionCard(BaseModel):
    objective: str
    prerequisites: list[str]
    action_steps: list[ActionStep]
    acceptance_criteria: list[str]


class TabContent(BaseModel):
    essential_reading: list[ContentItem]
    commands: list[ContentItem]
    common_issues: list[ContentItem]


class RelatedReadingItem(BaseModel):
    chapter: str
    title: str
    why: str


class RelatedReading(BaseModel):
    must_read: list[RelatedReadingItem]
    optional: list[RelatedReadingItem]
    extend: list[RelatedReadingItem]


class VisualTodoItem(BaseModel):
    id: str
    title: str
    type: str = "animation"  # animation | interactive | diagram
    trigger_after_action: Optional[int] = None
    what_to_show: str
    interactive_controls: list[str] = []
    why_it_helps: str = ""
    status: str = "todo"
    embed_url: Optional[str] = None


class MicroExperiment(BaseModel):
    title: str
    change_what: str
    expected_effect: str
    why_it_matters: str


class KnowledgePoints(BaseModel):
    must_know: list[KnowledgePoint]
    will_encounter: list[KnowledgePoint]
    error_reference: list[KnowledgePoint]


class StepDetailResponse(BaseModel):
    execution_card: ExecutionCard
    tabs: TabContent
    related_reading: RelatedReading
    knowledge_points: KnowledgePoints
    visual_todos: list[VisualTodoItem] = []
    micro_experiments: list[MicroExperiment] = []
