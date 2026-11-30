"""Hybrid Graph-RAG Retriever combining dense vector search + NetworkX traversal via RRF."""

from __future__ import annotations

import time
from typing import Dict, List, Literal, Optional, Set, Tuple

from app.core.config import settings
from app.schemas.domain import Citation, GraphPathStep, PolicyChunk
from app.schemas.requests import (
    LatencyBreakdown,
    QueryResponse,
    VectorHitTelemetry,
)
from app.services.graph_engine import GraphEngine
from app.services.guardrails import GuardrailService
from app.services.vector_store import VectorStore


class HybridRetriever:
    """Orchestrates vector retrieval, BFS/DFS graph traversal, RRF fusion, and guardrails."""

    def __init__(
        self,
        graph_engine: GraphEngine,
        vector_store: VectorStore,
        guardrails: Optional[GuardrailService] = None,
    ) -> None:
        self.graph_engine = graph_engine
        self.vector_store = vector_store
        self.guardrails = guardrails or GuardrailService()

    def query(
        self,
        query_text: str,
        max_hops: int = settings.DEFAULT_MAX_HOPS,
        traversal_algo: Literal["BFS", "DFS"] = "BFS",
        policy_id: Optional[str] = None,
        top_k: int = settings.DEFAULT_TOP_K,
    ) -> QueryResponse:
        t_start = time.perf_counter()

        # 1. Dense Vector Search
        t_vec_start = time.perf_counter()
        vector_hits = self.vector_store.search(query_text, top_k=top_k * 2, policy_id=policy_id)
        vector_ms = round((time.perf_counter() - t_vec_start) * 1000, 2)

        # 2. Directed Graph Traversal (BFS or DFS)
        t_graph_start = time.perf_counter()
        matched_entities = self.graph_engine.match_query_entities(query_text)
        graph_path, active_nodes, active_edges = self._traverse_graph(
            matched_entities=matched_entities,
            algo=traversal_algo,
            max_hops=max_hops,
        )
        graph_ms = round((time.perf_counter() - t_graph_start) * 1000, 2)

        # 3. Reciprocal Rank Fusion (RRF) combining vector rank & graph proximity
        t_rrf_start = time.perf_counter()
        fused_hits, telemetry = self._reciprocal_rank_fusion(
            vector_hits=vector_hits,
            active_nodes=active_nodes,
            top_k=top_k,
        )
        rerank_ms = round((time.perf_counter() - t_rrf_start) * 1000, 2)

        # 4. Grounding & Hallucination Guardrail Check
        t_guard_start = time.perf_counter()
        grounding_score, fallback_triggered, fallback_detail = self.guardrails.evaluate(
            query=query_text,
            retrieved_hits=fused_hits,
            matched_entities=matched_entities,
            graph_engine=self.graph_engine,
            all_chunks=self.vector_store.chunks,
        )
        guardrail_ms = round((time.perf_counter() - t_guard_start) * 1000, 2)

        # 5. Build Verifiable Citations & Grounded Answer
        if fallback_triggered:
            citations: List[Citation] = []
            answer = (
                f"Insufficient grounded evidence in the ingested policy corpus "
                f"(grounding score: {grounding_score:.2f} < {self.guardrails.threshold:.2f}). "
                f"Please review the suggested closest clauses below."
            )
            status: Literal["VERIFIED", "UNVERIFIED_INSUFFICIENT_EVIDENCE"] = (
                "UNVERIFIED_INSUFFICIENT_EVIDENCE"
            )
        else:
            citations = self._build_citations(fused_hits[:4])
            answer = self._synthesize_grounded_answer(
                query=query_text,
                citations=citations,
                graph_path=graph_path,
                traversal_algo=traversal_algo,
            )
            status = "VERIFIED"

        total_ms = round((time.perf_counter() - t_start) * 1000, 2)

        return QueryResponse(
            query=query_text,
            answer=answer,
            status=status,
            traversal_algo=traversal_algo,
            max_hops=max_hops,
            grounding_score=grounding_score,
            fallback_triggered=fallback_triggered,
            fallback_detail=fallback_detail,
            citations=citations,
            graph_path=graph_path,
            active_node_ids=sorted(active_nodes),
            active_edges=active_edges,
            top_k_telemetry=telemetry,
            latency=LatencyBreakdown(
                vector_ms=vector_ms,
                graph_ms=graph_ms,
                rerank_ms=rerank_ms,
                guardrail_ms=guardrail_ms,
                total_ms=total_ms,
            ),
        )

    def _traverse_graph(
        self,
        matched_entities: List[str],
        algo: Literal["BFS", "DFS"],
        max_hops: int,
    ) -> Tuple[List[GraphPathStep], Set[str], List[Dict[str, str]]]:
        """Run BFS or DFS across matched entities to collect active path & subgraph."""
        steps: List[GraphPathStep] = []
        active_nodes: Set[str] = set(matched_entities)
        seen_step_keys: Set[Tuple[str, str, str]] = set()

        if len(matched_entities) >= 2:
            for i in range(len(matched_entities) - 1):
                path = self.graph_engine.find_traversal_path(
                    start_node=matched_entities[i],
                    end_node=matched_entities[i + 1],
                    algo=algo,
                    max_hops=max_hops,
                )
                for step in path:
                    key = (step.from_node, step.relationship, step.to_node)
                    if key not in seen_step_keys:
                        seen_step_keys.add(key)
                        steps.append(step)
                        active_nodes.add(step.from_node)
                        active_nodes.add(step.to_node)

        if not steps and matched_entities:
            path = self.graph_engine.find_traversal_path(
                start_node=matched_entities[0],
                end_node=None,
                algo=algo,
                max_hops=min(max_hops, 2),
            )
            for step in path[:8]:
                key = (step.from_node, step.relationship, step.to_node)
                if key not in seen_step_keys:
                    seen_step_keys.add(key)
                    steps.append(step)
                    active_nodes.add(step.from_node)
                    active_nodes.add(step.to_node)

        active_edges = [
            {
                "source": s.from_node,
                "target": s.to_node,
                "relationship": s.relationship,
            }
            for s in steps
        ]
        return steps, active_nodes, active_edges

    def _reciprocal_rank_fusion(
        self,
        vector_hits: List[Tuple[PolicyChunk, float]],
        active_nodes: Set[str],
        top_k: int,
    ) -> Tuple[List[Tuple[PolicyChunk, float]], List[VectorHitTelemetry]]:
        """Fuse dense vector scores with graph node proximity using RRF."""
        k = settings.RRF_K
        active_clauses = {
            n.replace("Clause ", "").strip()
            for n in active_nodes
            if n.startswith("Clause ")
        }
        active_lower = {n.lower() for n in active_nodes}

        # Rank by graph relevance
        graph_scored: List[Tuple[int, float]] = []
        for idx, (chunk, _) in enumerate(vector_hits):
            g_score = 0.0
            if chunk.clause_id in active_clauses:
                g_score += 0.65
            chunk_lower = chunk.text.lower()
            entity_hits = sum(1 for ent in active_lower if ent in chunk_lower)
            g_score += min(0.35, entity_hits * 0.15)
            graph_scored.append((idx, round(min(1.0, g_score), 4)))

        graph_order = sorted(graph_scored, key=lambda x: x[1], reverse=True)
        graph_rank_map = {idx: rank + 1 for rank, (idx, _) in enumerate(graph_order)}
        graph_score_map = dict(graph_scored)

        fused: List[Tuple[PolicyChunk, float, float, float]] = []
        for vec_rank_0, (chunk, vec_score) in enumerate(vector_hits):
            vec_rank = vec_rank_0 + 1
            g_rank = graph_rank_map[vec_rank_0]
            g_score = graph_score_map[vec_rank_0]
            rrf = (1.0 / (k + vec_rank)) + (1.0 / (k + g_rank))
            fused.append((chunk, vec_score, g_score, round(rrf, 5)))

        fused.sort(key=lambda item: (item[3], item[1]), reverse=True)
        top_fused = fused[:top_k]

        telemetry = [
            VectorHitTelemetry(
                chunk_id=c.chunk_id,
                clause_id=c.clause_id,
                page_number=c.page_number,
                policy_id=c.policy_id,
                vector_score=v_s,
                graph_score=g_s,
                rrf_score=rrf_s,
            )
            for c, v_s, g_s, rrf_s in top_fused
        ]
        return [(c, v_s) for c, v_s, _, _ in top_fused], telemetry

    def _build_citations(self, hits: List[Tuple[PolicyChunk, float]]) -> List[Citation]:
        citations: List[Citation] = []
        seen_keys: Set[Tuple[str, int, str]] = set()
        for idx, (chunk, score) in enumerate(hits, start=1):
            key = (chunk.policy_id, chunk.page_number, chunk.clause_id)
            if key in seen_keys:
                continue
            seen_keys.add(key)
            snippet = chunk.text.strip()
            if len(snippet) > 280:
                snippet = snippet[:277].rstrip() + "..."
            citations.append(
                Citation(
                    citation_id=f"cit_{idx}",
                    policy_id=chunk.policy_id,
                    policy_name=chunk.policy_name,
                    page_number=chunk.page_number,
                    section_title=chunk.section_title,
                    clause_id=chunk.clause_id,
                    snippet_quote=snippet,
                    character_start=chunk.character_start,
                    character_end=chunk.character_end,
                    confidence=round(min(0.99, max(0.65, score + 0.25)), 2),
                )
            )
        return citations

    def _synthesize_grounded_answer(
        self,
        query: str,
        citations: List[Citation],
        graph_path: List[GraphPathStep],
        traversal_algo: str,
    ) -> str:
        """Synthesize a concise, structured zero-hallucination answer from retrieved citations."""
        if not citations:
            return "No verifiable policy clauses matched your query."

        lines: List[str] = ["### Policy Findings"]
        for cit in citations:
            badge = f"[p. {cit.page_number} · §{cit.clause_id}]"
            sentences = [s.strip() for s in cit.snippet_quote.split(".") if len(s.strip()) > 20]
            summary_sent = sentences[0] if sentences else cit.snippet_quote
            lines.append(f"- **{cit.section_title}**: {summary_sent}. {badge}")

        if graph_path:
            chain = " → ".join(
                [graph_path[0].from_node] + [f"[{s.relationship}]→ {s.to_node}" for s in graph_path[:4]]
            )
            lines.append("")
            lines.append(f"**{traversal_algo} Multi-Hop Rule Path:** `{chain}`")

        return "\n".join(lines)
