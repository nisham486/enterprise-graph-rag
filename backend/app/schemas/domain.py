"""Domain models for chunks, graph nodes/edges, citations, and telemetry."""

from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class NodeType(str, Enum):
    ENTITY = "Entity"
    CLAUSE = "Clause"
    PENALTY = "Penalty"
    EXCEPTION = "Exception"
    POLICY = "Policy"


class EdgeType(str, Enum):
    GOVERNS = "GOVERNS"
    OVERRIDES = "OVERRIDES"
    EXCLUDES = "EXCLUDES"
    REQUIRES = "REQUIRES"
    TRIGGERS_PENALTY = "TRIGGERS_PENALTY"
    REFERENCES = "REFERENCES"


class PolicyChunk(BaseModel):
    """Structured section-aware chunk extracted from a policy PDF."""

    chunk_id: str
    policy_id: str
    policy_name: str
    page_number: int = Field(..., ge=1, description="1-indexed PDF page number")
    section_title: str
    clause_id: str
    text: str
    character_start: int = Field(..., ge=0)
    character_end: int = Field(..., ge=0)


class PageDocument(BaseModel):
    """Full page text with metadata for the Citation Inspector."""

    policy_id: str
    policy_name: str
    page_number: int = Field(..., ge=1)
    raw_text: str
    chunks: List[PolicyChunk] = Field(default_factory=list)


class GraphNode(BaseModel):
    """Directed graph node representing an Entity, Clause, Penalty, or Policy."""

    id: str
    label: str
    node_type: NodeType
    policy_id: Optional[str] = None
    clause_id: Optional[str] = None
    page_number: Optional[int] = None
    section_title: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class GraphEdge(BaseModel):
    """Directed typed relationship between two graph nodes."""

    source: str
    target: str
    relationship: EdgeType
    weight: float = 1.0
    clause_id: Optional[str] = None
    page_number: Optional[int] = None
    description: Optional[str] = None


class Citation(BaseModel):
    """Verifiable page-level source citation."""

    citation_id: str
    policy_id: str
    policy_name: str
    page_number: int = Field(..., ge=1)
    section_title: str
    clause_id: str
    snippet_quote: str
    character_start: int = Field(..., ge=0)
    character_end: int = Field(..., ge=0)
    confidence: float = Field(..., ge=0.0, le=1.0)


class GraphPathStep(BaseModel):
    """Single hop in a graph traversal trace."""

    from_node: str
    relationship: str
    to_node: str
    clause_id: Optional[str] = None
    page_number: Optional[int] = None


class HighlightSpan(BaseModel):
    """Character span to highlight in the Citation Inspector."""

    character_start: int
    character_end: int
    clause_id: str
    quote: str
