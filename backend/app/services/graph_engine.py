"""Directed Knowledge Graph Engine using NetworkX DiGraph and explicit Adjacency Lists."""

from __future__ import annotations

import re
from collections import deque
from typing import Any, Dict, List, Optional, Set, Tuple

import networkx as nx

from app.schemas.domain import (
    EdgeType,
    GraphEdge,
    GraphNode,
    GraphPathStep,
    NodeType,
    PolicyChunk,
)

# Canonical enterprise policy entities for deterministic extraction & graph linking
CANONICAL_ENTITIES: Dict[str, Tuple[str, NodeType]] = {
    "data controller": ("Data Controller", NodeType.ENTITY),
    "sub-processor": ("Sub-Processor", NodeType.ENTITY),
    "service provider": ("Service Provider", NodeType.ENTITY),
    "sla tier 1": ("SLA Tier 1", NodeType.ENTITY),
    "force majeure event": ("Force Majeure Event", NodeType.EXCEPTION),
    "force majeure": ("Force Majeure Event", NodeType.EXCEPTION),
    "notice window": ("Notice Window", NodeType.ENTITY),
    "liquidated damages": ("Liquidated Damages", NodeType.PENALTY),
    "service credit": ("Service Credit", NodeType.PENALTY),
    "liability": ("Liability Cap", NodeType.ENTITY),
    "standard contractual clauses": ("Cross-Border SCCs", NodeType.ENTITY),
}

CLAUSE_REF_RE = re.compile(r"(?:Clause|Section)\s+(\d+(?:\.\d+){0,3})", re.IGNORECASE)


class GraphEngine:
    """NetworkX DiGraph + explicit Adjacency List engine with custom BFS & DFS."""

    def __init__(self) -> None:
        self.graph: nx.DiGraph = nx.DiGraph()
        self.adjacency_list: Dict[str, List[Dict[str, Any]]] = {}
        self.nodes_by_id: Dict[str, GraphNode] = {}
        self.edges: List[GraphEdge] = []

    def clear(self) -> None:
        """Reset the graph state."""
        self.graph.clear()
        self.adjacency_list.clear()
        self.nodes_by_id.clear()
        self.edges.clear()

    def add_node(self, node: GraphNode) -> None:
        """Add or update a node in both NetworkX DiGraph and adjacency list."""
        self.nodes_by_id[node.id] = node
        self.graph.add_node(
            node.id,
            label=node.label,
            node_type=node.node_type.value,
            policy_id=node.policy_id,
            clause_id=node.clause_id,
            page_number=node.page_number,
            section_title=node.section_title,
        )
        if node.id not in self.adjacency_list:
            self.adjacency_list[node.id] = []

    def add_edge(self, edge: GraphEdge) -> None:
        """Add a directed typed edge to NetworkX DiGraph and explicit adjacency list."""
        if edge.source not in self.nodes_by_id or edge.target not in self.nodes_by_id:
            return

        # Avoid duplicate identical edges
        for existing in self.adjacency_list.get(edge.source, []):
            if existing["target"] == edge.target and existing["relationship"] == edge.relationship.value:
                return

        self.edges.append(edge)
        self.graph.add_edge(
            edge.source,
            edge.target,
            relationship=edge.relationship.value,
            weight=edge.weight,
            clause_id=edge.clause_id,
            page_number=edge.page_number,
            description=edge.description,
        )
        self.adjacency_list.setdefault(edge.source, []).append(
            {
                "target": edge.target,
                "relationship": edge.relationship.value,
                "weight": edge.weight,
                "clause_id": edge.clause_id or "",
                "page_number": str(edge.page_number or ""),
                "description": edge.description or "",
            }
        )

    def build_from_chunks(self, chunks: List[PolicyChunk]) -> None:
        """Populate graph nodes and typed directed edges from parsed policy chunks."""
        clause_nodes_seen: Dict[str, GraphNode] = {}

        for chunk in chunks:
            clause_node_id = f"Clause {chunk.clause_id}"
            if clause_node_id not in self.nodes_by_id:
                c_node = GraphNode(
                    id=clause_node_id,
                    label=clause_node_id,
                    node_type=NodeType.CLAUSE,
                    policy_id=chunk.policy_id,
                    clause_id=chunk.clause_id,
                    page_number=chunk.page_number,
                    section_title=chunk.section_title,
                )
                self.add_node(c_node)
                clause_nodes_seen[clause_node_id] = c_node

            text_lower = chunk.text.lower()

            # Detect canonical entities in chunk and link to clause
            found_entities: List[str] = []
            for keyword, (canonical_label, n_type) in CANONICAL_ENTITIES.items():
                if keyword in text_lower:
                    if canonical_label not in self.nodes_by_id:
                        self.add_node(
                            GraphNode(
                                id=canonical_label,
                                label=canonical_label,
                                node_type=n_type,
                                policy_id=chunk.policy_id,
                                clause_id=chunk.clause_id,
                                page_number=chunk.page_number,
                                section_title=chunk.section_title,
                            )
                        )
                    if canonical_label not in found_entities:
                        found_entities.append(canonical_label)

            # Infer directed relationship between clause and entities
            for entity_id in found_entities:
                rel = self._infer_relationship(text_lower, entity_id)
                self.add_edge(
                    GraphEdge(
                        source=clause_node_id,
                        target=entity_id,
                        relationship=rel,
                        clause_id=chunk.clause_id,
                        page_number=chunk.page_number,
                        description=f"{clause_node_id} {rel.value} {entity_id}",
                    )
                )

            # Link cross-referenced clauses
            for match in CLAUSE_REF_RE.finditer(chunk.text):
                ref_clause_id = f"Clause {match.group(1)}"
                if ref_clause_id != clause_node_id:
                    if ref_clause_id not in self.nodes_by_id:
                        self.add_node(
                            GraphNode(
                                id=ref_clause_id,
                                label=ref_clause_id,
                                node_type=NodeType.CLAUSE,
                                policy_id=chunk.policy_id,
                                clause_id=match.group(1),
                            )
                        )
                    rel = EdgeType.OVERRIDES if "override" in text_lower else EdgeType.REFERENCES
                    self.add_edge(
                        GraphEdge(
                            source=clause_node_id,
                            target=ref_clause_id,
                            relationship=rel,
                            clause_id=chunk.clause_id,
                            page_number=chunk.page_number,
                            description=f"{clause_node_id} {rel.value} {ref_clause_id}",
                        )
                    )

        # Add semantic domain links between key enterprise entities when present
        self._add_domain_rule_edges()

    def _infer_relationship(self, text_lower: str, entity_id: str) -> EdgeType:
        if entity_id in ("Liquidated Damages", "Service Credit") or "triggers_penalty" in text_lower or "liquidated damages" in text_lower:
            if entity_id in ("Liquidated Damages", "Service Credit"):
                return EdgeType.TRIGGERS_PENALTY
        if "exclude" in text_lower and entity_id in ("Force Majeure Event", "Sub-Processor"):
            return EdgeType.EXCLUDES
        if "override" in text_lower:
            return EdgeType.OVERRIDES
        if "require" in text_lower or "must" in text_lower or "written notice" in text_lower:
            return EdgeType.REQUIRES
        return EdgeType.GOVERNS

    def _add_domain_rule_edges(self) -> None:
        """Connect core policy entities when they co-exist in the ingested corpus."""
        candidate_edges = [
            ("Data Controller", "Sub-Processor", EdgeType.GOVERNS, "4.1", 1),
            ("Sub-Processor", "Notice Window", EdgeType.REQUIRES, "9.2", 2),
            ("SLA Tier 1", "Liquidated Damages", EdgeType.TRIGGERS_PENALTY, "14.2.1", 4),
            ("Force Majeure Event", "SLA Tier 1", EdgeType.OVERRIDES, "12.1", 3),
            ("Force Majeure Event", "Notice Window", EdgeType.REQUIRES, "9.2", 2),
            ("Notice Window", "Liquidated Damages", EdgeType.GOVERNS, "9.2", 2),
            ("Service Provider", "SLA Tier 1", EdgeType.GOVERNS, "1.1", 1),
        ]
        for src, dst, rel, clause_id, page_num in candidate_edges:
            if src in self.nodes_by_id and dst in self.nodes_by_id:
                self.add_edge(
                    GraphEdge(
                        source=src,
                        target=dst,
                        relationship=rel,
                        clause_id=clause_id,
                        page_number=page_num,
                        description=f"{src} {rel.value} {dst}",
                    )
                )

    def get_adjacency_list(self) -> Dict[str, List[Dict[str, str]]]:
        """Return explicit adjacency list representation."""
        return {
            node_id: [
                {
                    "target": str(edge["target"]),
                    "relationship": str(edge["relationship"]),
                    "clause_id": str(edge.get("clause_id", "")),
                    "page_number": str(edge.get("page_number", "")),
                }
                for edge in edges
            ]
            for node_id, edges in self.adjacency_list.items()
        }

    def get_node_neighbors(self, node_id: str) -> List[Dict[str, Any]]:
        """Return outgoing and incoming neighbors for a node."""
        if node_id not in self.nodes_by_id:
            return []
        outgoing = [
            {"direction": "outgoing", **edge}
            for edge in self.adjacency_list.get(node_id, [])
        ]
        incoming = []
        for src, edges in self.adjacency_list.items():
            for edge in edges:
                if edge["target"] == node_id:
                    incoming.append(
                        {
                            "direction": "incoming",
                            "source": src,
                            "relationship": edge["relationship"],
                            "clause_id": edge.get("clause_id", ""),
                            "page_number": edge.get("page_number", ""),
                        }
                    )
        return outgoing + incoming

    def bfs_shortest_rule_path(
        self,
        start_node: str,
        end_node: str,
        max_hops: int = 5,
    ) -> List[GraphPathStep]:
        """Custom BFS over explicit adjacency lists to find shortest rule path."""
        if start_node not in self.adjacency_list or end_node not in self.adjacency_list:
            return []
        if start_node == end_node:
            return []

        visited: Set[str] = {start_node}
        queue: deque[Tuple[str, List[GraphPathStep]]] = deque([(start_node, [])])

        while queue:
            current, path = queue.popleft()
            if len(path) >= max_hops:
                continue

            for edge in self.adjacency_list.get(current, []):
                nxt = edge["target"]
                step = GraphPathStep(
                    from_node=current,
                    relationship=edge["relationship"],
                    to_node=nxt,
                    clause_id=edge.get("clause_id") or None,
                    page_number=int(edge["page_number"]) if str(edge.get("page_number", "")).isdigit() else None,
                )
                new_path = path + [step]
                if nxt == end_node:
                    return new_path
                if nxt not in visited:
                    visited.add(nxt)
                    queue.append((nxt, new_path))

        return []

    def dfs_exception_chain(
        self,
        start_node: str,
        end_node: Optional[str] = None,
        max_depth: int = 4,
    ) -> Tuple[List[GraphPathStep], bool]:
        """
        Depth-limited DFS with cycle detection (visited set + recursion_stack)
        to trace exception overrides, sub-clause dependencies, and multi-hop paths.
        Returns (path_steps, cycle_detected).
        """
        if start_node not in self.adjacency_list:
            return [], False

        visited: Set[str] = set()
        recursion_stack: Set[str] = set()
        best_path: List[GraphPathStep] = []
        cycle_detected = False

        def _dfs(current: str, depth: int, current_path: List[GraphPathStep]) -> bool:
            nonlocal best_path, cycle_detected
            visited.add(current)
            recursion_stack.add(current)

            if end_node is not None and current == end_node and current_path:
                best_path = list(current_path)
                recursion_stack.remove(current)
                return True

            if end_node is None and len(current_path) > len(best_path):
                best_path = list(current_path)

            if depth < max_depth:
                # Prioritize OVERRIDES / EXCLUDES / TRIGGERS_PENALTY edges for exception tracing
                priority = {"OVERRIDES": 0, "EXCLUDES": 1, "TRIGGERS_PENALTY": 2, "REQUIRES": 3}
                neighbors = sorted(
                    self.adjacency_list.get(current, []),
                    key=lambda e: priority.get(e["relationship"], 4),
                )
                for edge in neighbors:
                    nxt = edge["target"]
                    if nxt in recursion_stack:
                        cycle_detected = True
                        continue
                    if nxt not in visited or end_node is not None:
                        step = GraphPathStep(
                            from_node=current,
                            relationship=edge["relationship"],
                            to_node=nxt,
                            clause_id=edge.get("clause_id") or None,
                            page_number=int(edge["page_number"])
                            if str(edge.get("page_number", "")).isdigit()
                            else None,
                        )
                        if _dfs(nxt, depth + 1, current_path + [step]):
                            recursion_stack.remove(current)
                            return True

            recursion_stack.remove(current)
            return False

        _dfs(start_node, 0, [])
        return best_path, cycle_detected

    def find_traversal_path(
        self,
        start_node: str,
        end_node: Optional[str] = None,
        algo: str = "BFS",
        max_hops: int = 4,
    ) -> List[GraphPathStep]:
        """Unified graph traversal entrypoint supporting BFS and DFS."""
        if algo.upper() == "DFS":
            path, _ = self.dfs_exception_chain(start_node, end_node=end_node, max_depth=max_hops)
            return path
        if end_node is None:
            # BFS neighborhood expansion up to max_hops
            if start_node not in self.adjacency_list:
                return []
            visited: Set[str] = {start_node}
            queue: deque[Tuple[str, int]] = deque([(start_node, 0)])
            steps: List[GraphPathStep] = []
            while queue:
                curr, depth = queue.popleft()
                if depth >= max_hops:
                    continue
                for edge in self.adjacency_list.get(curr, []):
                    nxt = edge["target"]
                    steps.append(
                        GraphPathStep(
                            from_node=curr,
                            relationship=edge["relationship"],
                            to_node=nxt,
                            clause_id=edge.get("clause_id") or None,
                            page_number=int(edge["page_number"])
                            if str(edge.get("page_number", "")).isdigit()
                            else None,
                        )
                    )
                    if nxt not in visited:
                        visited.add(nxt)
                        queue.append((nxt, depth + 1))
            return steps
        return self.bfs_shortest_rule_path(start_node, end_node, max_hops=max_hops)

    def match_query_entities(self, query: str) -> List[str]:
        """Match query text against graph node labels and canonical aliases."""
        q_lower = query.lower()
        matched: List[str] = []

        for alias, (canonical_label, _) in CANONICAL_ENTITIES.items():
            if alias in q_lower and canonical_label in self.nodes_by_id:
                if canonical_label not in matched:
                    matched.append(canonical_label)

        for match in CLAUSE_REF_RE.finditer(query):
            c_id = f"Clause {match.group(1)}"
            if c_id in self.nodes_by_id and c_id not in matched:
                matched.append(c_id)

        for node_id in self.nodes_by_id:
            if node_id.lower() in q_lower and node_id not in matched:
                matched.append(node_id)

        return matched
