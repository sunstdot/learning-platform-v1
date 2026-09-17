from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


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
    chapter_refs: list[str] = Field(default_factory=list)
    key_concepts: list[str] = Field(default_factory=list)
    introduced_concepts: list[str] = Field(default_factory=list)
    assumed_mastered: list[str] = Field(default_factory=list)
    prerequisites: list[str]
    input_artifacts: list[str] = Field(default_factory=list)
    bridge_from_previous: str = ""
    acceptance_criteria: list[str]
    deliverable: str = ""
    difficulty: str = "medium"
    estimated_minutes: int = 0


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


class KnowledgePoints(BaseModel):
    must_know: list[KnowledgePoint]
    will_encounter: list[KnowledgePoint]
    error_reference: list[KnowledgePoint]


class StepDetailResponse(BaseModel):
    execution_card: ExecutionCard
    tabs: TabContent
    related_reading: RelatedReading
    knowledge_points: KnowledgePoints
