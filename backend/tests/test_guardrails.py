"""Tests for Hallucination Fallback Guardrail and API integration."""

from pathlib import Path
from fastapi.testclient import TestClient

from app.main import app
from app.services.graph_engine import GraphEngine
from app.services.hybrid_retriever import HybridRetriever
from app.services.pdf_parser import PDFParserService, seed_sample_policies
from app.services.vector_store import VectorStore


def test_hallucination_fallback_out_of_scope(tmp_path: Path) -> None:
    seeded = seed_sample_policies(tmp_path)
    parser = PDFParserService()
    graph = GraphEngine()
    vector = VectorStore()

    for pdf in seeded:
        _, chunks = parser.parse_pdf_file(pdf)
        vector.add_chunks(chunks)
        graph.build_from_chunks(chunks)

    retriever = HybridRetriever(graph_engine=graph, vector_store=vector)
    res = retriever.query(
        query_text="What is the quantum encryption cryptocurrency reimbursement rate for lunar satellites?",
        max_hops=3,
        traversal_algo="DFS",
    )

    assert res.fallback_triggered is True
    assert res.status == "UNVERIFIED_INSUFFICIENT_EVIDENCE"
    assert res.grounding_score < 0.65
    assert res.fallback_detail is not None
    assert len(res.fallback_detail.suggested_closest_clauses) >= 1


def test_api_end_to_end_endpoints() -> None:
    with TestClient(app) as client:
        health = client.get("/api/v1/health")
        assert health.status_code == 200
        assert health.json()["policies_loaded"] >= 2

        schema = client.get("/api/v1/graph/schema")
        assert schema.status_code == 200
        assert schema.json()["node_count"] > 0

        q_res = client.post(
            "/api/v1/query",
            json={
                "query": "When does Force Majeure Event override SLA Tier 1 penalties?",
                "max_hops": 3,
                "traversal_algo": "BFS",
            },
        )
        assert q_res.status_code == 200
        body = q_res.json()
        assert body["status"] == "VERIFIED"
        assert len(body["citations"]) >= 1
