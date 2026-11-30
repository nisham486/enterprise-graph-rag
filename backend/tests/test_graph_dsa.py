"""Tests for custom NetworkX DiGraph BFS shortest path and DFS cycle-safe traversal."""

from app.schemas.domain import EdgeType, GraphEdge, GraphNode, NodeType
from app.services.graph_engine import GraphEngine


def _build_sample_graph() -> GraphEngine:
    engine = GraphEngine()
    for nid, ntype in [
        ("Data Controller", NodeType.ENTITY),
        ("Sub-Processor", NodeType.ENTITY),
        ("Notice Window", NodeType.ENTITY),
        ("Force Majeure Event", NodeType.ENTITY),
        ("SLA Tier 1", NodeType.ENTITY),
        ("Liquidated Damages", NodeType.PENALTY),
    ]:
        engine.add_node(GraphNode(id=nid, label=nid, node_type=ntype))

    engine.add_edge(GraphEdge(source="Data Controller", target="Sub-Processor", relationship=EdgeType.GOVERNS, clause_id="4.1", page_number=1))
    engine.add_edge(GraphEdge(source="Sub-Processor", target="Notice Window", relationship=EdgeType.REQUIRES, clause_id="9.2", page_number=2))
    engine.add_edge(GraphEdge(source="Notice Window", target="Liquidated Damages", relationship=EdgeType.GOVERNS, clause_id="14.2.1", page_number=4))
    engine.add_edge(GraphEdge(source="Data Controller", target="SLA Tier 1", relationship=EdgeType.GOVERNS, clause_id="1.1", page_number=1))
    engine.add_edge(GraphEdge(source="SLA Tier 1", target="Liquidated Damages", relationship=EdgeType.TRIGGERS_PENALTY, clause_id="14.2.1", page_number=4))
    # Cycle: Liquidated Damages -> Force Majeure Event -> SLA Tier 1
    engine.add_edge(GraphEdge(source="Liquidated Damages", target="Force Majeure Event", relationship=EdgeType.REFERENCES, clause_id="12.1", page_number=3))
    engine.add_edge(GraphEdge(source="Force Majeure Event", target="SLA Tier 1", relationship=EdgeType.OVERRIDES, clause_id="12.1", page_number=3))
    return engine


def test_bfs_shortest_rule_path() -> None:
    engine = _build_sample_graph()
    path = engine.bfs_shortest_rule_path("Data Controller", "Liquidated Damages", max_hops=4)
    # Shortest path is 2 hops: Data Controller -> SLA Tier 1 -> Liquidated Damages
    assert len(path) == 2
    assert path[0].from_node == "Data Controller"
    assert path[0].to_node == "SLA Tier 1"
    assert path[1].to_node == "Liquidated Damages"


def test_dfs_exception_chain_cycle_detection() -> None:
    engine = _build_sample_graph()
    path, cycle_detected = engine.dfs_exception_chain("SLA Tier 1", end_node=None, max_depth=5)
    assert len(path) >= 2
    assert cycle_detected is True
    # Ensure depth limit is respected
    assert len(path) <= 5
