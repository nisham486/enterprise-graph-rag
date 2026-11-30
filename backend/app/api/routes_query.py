"""Hybrid Graph-RAG Query endpoint."""

from fastapi import APIRouter

from app.schemas.requests import QueryRequest, QueryResponse
from app.services.state import app_state

router = APIRouter(tags=["Query"])


@router.post("/query", response_model=QueryResponse)
async def query_copilot(payload: QueryRequest) -> QueryResponse:
    """Execute hybrid vector + NetworkX BFS/DFS retrieval with verifiable citations and guardrails."""
    return app_state.retriever.query(
        query_text=payload.query,
        max_hops=payload.max_hops,
        traversal_algo=payload.traversal_algo,
        policy_id=payload.policy_id,
    )
