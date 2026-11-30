"""Knowledge Graph schema & traversal introspection endpoints."""

from typing import Dict, List, Literal, Optional
from fastapi import APIRouter, HTTPException, Query

from app.schemas.requests import GraphSchemaResponse
from app.services.state import app_state

router = APIRouter(tags=["Knowledge Graph"])


@router.get("/graph/schema", response_model=GraphSchemaResponse)
async def get_graph_schema() -> GraphSchemaResponse:
    """Return full graph payload (nodes, directed edges, adjacency list) for Cytoscape rendering."""
    return GraphSchemaResponse(
        node_count=len(app_state.graph_engine.nodes_by_id),
        edge_count=len(app_state.graph_engine.edges),
        nodes=list(app_state.graph_engine.nodes_by_id.values()),
        edges=app_state.graph_engine.edges,
        adjacency_list=app_state.graph_engine.get_adjacency_list(),
    )


@router.get("/graph/neighbors/{node_id}")
async def get_node_neighbors(node_id: str) -> Dict[str, object]:
    """Return incoming and outgoing neighbors for a specific node."""
    if node_id not in app_state.graph_engine.nodes_by_id:
        raise HTTPException(status_code=404, detail=f"Node '{node_id}' not found.")
    return {
        "node": app_state.graph_engine.nodes_by_id[node_id],
        "neighbors": app_state.graph_engine.get_node_neighbors(node_id),
    }


@router.get("/graph/traverse")
async def traverse_graph(
    start_node: str = Query(...),
    end_node: Optional[str] = Query(default=None),
    algo: Literal["BFS", "DFS"] = Query(default="BFS"),
    max_hops: int = Query(default=4, ge=1, le=6),
) -> Dict[str, object]:
    """Run BFS or DFS traversal between nodes."""
    steps = app_state.graph_engine.find_traversal_path(
        start_node=start_node,
        end_node=end_node,
        algo=algo,
        max_hops=max_hops,
    )
    return {
        "algo": algo,
        "start_node": start_node,
        "end_node": end_node,
        "steps": steps,
    }
