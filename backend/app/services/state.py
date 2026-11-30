"""Shared application state container for ingested policies, graph, and vector index."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List

from app.core.config import settings
from app.core.logging import logger
from app.schemas.domain import PageDocument, PolicyChunk
from app.services.graph_engine import GraphEngine
from app.services.guardrails import GuardrailService
from app.services.hybrid_retriever import HybridRetriever
from app.services.pdf_parser import PDFParserService, seed_sample_policies
from app.services.vector_store import VectorStore


class CopilotAppState:
    """Holds in-memory policy pages, chunks, NetworkX graph, and vector store."""

    def __init__(self) -> None:
        self.pdf_parser = PDFParserService()
        self.graph_engine = GraphEngine()
        self.vector_store = VectorStore()
        self.guardrails = GuardrailService()
        self.retriever = HybridRetriever(
            graph_engine=self.graph_engine,
            vector_store=self.vector_store,
            guardrails=self.guardrails,
        )
        self.pages_by_policy: Dict[str, Dict[int, PageDocument]] = {}
        self.policy_meta: Dict[str, Dict[str, object]] = {}

    def reset(self) -> None:
        self.graph_engine.clear()
        self.vector_store.clear()
        self.pages_by_policy.clear()
        self.policy_meta.clear()

    def ingest_pdf_path(self, pdf_path: Path, policy_id: str | None = None, policy_name: str | None = None) -> Dict[str, object]:
        pages, chunks = self.pdf_parser.parse_pdf_file(
            pdf_path=pdf_path,
            policy_id=policy_id,
            policy_name=policy_name,
        )
        if not pages:
            return {"policy_id": policy_id or pdf_path.stem, "pages": 0, "chunks": 0}

        pid = pages[0].policy_id
        pname = pages[0].policy_name
        self.pages_by_policy[pid] = {p.page_number: p for p in pages}
        self.policy_meta[pid] = {
            "policy_id": pid,
            "policy_name": pname,
            "page_count": len(pages),
            "chunk_count": len(chunks),
        }

        self.vector_store.add_chunks(chunks)
        self.graph_engine.build_from_chunks(chunks)
        logger.info("Ingested policy '%s' (%d pages, %d chunks)", pname, len(pages), len(chunks))
        return self.policy_meta[pid]

    def seed_and_ingest_defaults(self, reset_existing: bool = False) -> List[Dict[str, object]]:
        if reset_existing:
            self.reset()
        sample_paths = seed_sample_policies(settings.SAMPLE_POLICIES_DIR)
        ingested: List[Dict[str, object]] = []
        for path in sample_paths:
            pid = path.stem.lower().replace(" ", "_")
            if pid not in self.policy_meta or reset_existing:
                ingested.append(self.ingest_pdf_path(path, policy_id=pid, policy_name=path.name))
            else:
                ingested.append(self.policy_meta[pid])
        return ingested


app_state = CopilotAppState()
