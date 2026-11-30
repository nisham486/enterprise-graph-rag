"""Tests for Hybrid Graph-RAG retrieval and page-level citation accuracy."""

from pathlib import Path
from app.services.graph_engine import GraphEngine
from app.services.hybrid_retriever import HybridRetriever
from app.services.pdf_parser import PDFParserService, seed_sample_policies
from app.services.vector_store import VectorStore


def test_citation_accuracy_and_graph_path(tmp_path: Path) -> None:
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
        query_text="What Liquidated Damages apply for SLA Tier 1 downtime and how does Notice Window affect Force Majeure Event?",
        max_hops=4,
        traversal_algo="BFS",
    )

    assert res.status == "VERIFIED"
    assert res.fallback_triggered is False
    assert res.grounding_score >= 0.65
    assert len(res.citations) >= 1

    # Verify every citation points to a real 1-indexed page and clause ID
    for cit in res.citations:
        assert cit.page_number >= 1
        assert cit.clause_id
        assert cit.snippet_quote
        assert f"[p. {cit.page_number}" in res.answer
