"""API request and response Pydantic v2 schemas."""

from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field

from app.schemas.domain import Citation, GraphEdge, GraphNode, GraphPathStep, HighlightSpan


class IngestResponse(BaseModel):
    status: str
    policies_ingested: List[Dict[str, object]]
    total_pages: int
    total_chunks: int
    node_count: int
    edge_count: int
    message: str


class QueryRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=2000)
    max_hops: int = Field(default=3, ge=1, le=6)
    traversal_algo: Literal["BFS", "DFS"] = "BFS"
    policy_id: Optional[str] = None


class VectorHitTelemetry(BaseModel):
    chunk_id: str
    clause_id: str
    page_number: int
    policy_id: str
    vector_score: float
    graph_score: float
    rrf_score: float


class LatencyBreakdown(BaseModel):
    vector_ms: float
    graph_ms: float
    rerank_ms: float
    guardrail_ms: float
    total_ms: float


class GuardrailFallback(BaseModel):
    status: str = "UNVERIFIED_INSUFFICIENT_EVIDENCE"
    grounding_score: float
    message: str
    missing_entities: List[str] = Field(default_factory=list)
    suggested_closest_clauses: List[str] = Field(default_factory=list)


class QueryResponse(BaseModel):
    query: str
    answer: str
    status: Literal["VERIFIED", "UNVERIFIED_INSUFFICIENT_EVIDENCE"]
    traversal_algo: Literal["BFS", "DFS"]
    max_hops: int
    grounding_score: float = Field(..., ge=0.0, le=1.0)
    fallback_triggered: bool
    fallback_detail: Optional[GuardrailFallback] = None
    citations: List[Citation] = Field(default_factory=list)
    graph_path: List[GraphPathStep] = Field(default_factory=list)
    active_node_ids: List[str] = Field(default_factory=list)
    active_edges: List[Dict[str, str]] = Field(default_factory=list)
    top_k_telemetry: List[VectorHitTelemetry] = Field(default_factory=list)
    latency: LatencyBreakdown


class GraphSchemaResponse(BaseModel):
    node_count: int
    edge_count: int
    nodes: List[GraphNode]
    edges: List[GraphEdge]
    adjacency_list: Dict[str, List[Dict[str, str]]]


class DocumentPageResponse(BaseModel):
    policy_id: str
    policy_name: str
    page_number: int
    total_pages: int
    raw_text: str
    highlighted_spans: List[HighlightSpan] = Field(default_factory=list)
