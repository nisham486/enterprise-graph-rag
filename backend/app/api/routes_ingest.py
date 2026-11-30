"""Ingestion & Document Page endpoints."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path
from typing import Dict, List, Optional

from fastapi import APIRouter, File, HTTPException, Query, UploadFile

from app.schemas.domain import HighlightSpan
from app.schemas.requests import DocumentPageResponse, IngestResponse
from app.services.state import app_state

router = APIRouter(tags=["Ingestion & Documents"])


@router.post("/ingest", response_model=IngestResponse)
async def ingest_policy(
    file: Optional[UploadFile] = File(default=None),
    seed_defaults: bool = Query(default=False, description="Seed and ingest built-in sample policies"),
    reset: bool = Query(default=False, description="Reset existing corpus before ingesting"),
) -> IngestResponse:
    """Upload a policy PDF or seed default sample policies."""
    if reset and not file and not seed_defaults:
        app_state.reset()

    ingested_meta: List[Dict[str, object]] = []

    if file is not None:
        if not file.filename or not file.filename.lower().endswith(".pdf"):
            raise HTTPException(status_code=400, detail="Only PDF files are supported.")
        if reset:
            app_state.reset()
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            shutil.copyfileobj(file.file, tmp)
            tmp_path = Path(tmp.name)
        try:
            clean_id = Path(file.filename).stem.lower().replace(" ", "_")
            meta = app_state.ingest_pdf_path(
                tmp_path,
                policy_id=clean_id,
                policy_name=file.filename,
            )
            ingested_meta.append(meta)
        finally:
            tmp_path.unlink(missing_ok=True)
    elif seed_defaults or not app_state.policy_meta:
        ingested_meta = app_state.seed_and_ingest_defaults(reset_existing=reset)
    else:
        ingested_meta = list(app_state.policy_meta.values())

    total_pages = sum(len(pages) for pages in app_state.pages_by_policy.values())
    total_chunks = len(app_state.vector_store.chunks)

    return IngestResponse(
        status="success",
        policies_ingested=ingested_meta,
        total_pages=total_pages,
        total_chunks=total_chunks,
        node_count=len(app_state.graph_engine.nodes_by_id),
        edge_count=len(app_state.graph_engine.edges),
        message=f"Corpus ready: {len(app_state.policy_meta)} policies, {total_pages} pages, {total_chunks} chunks.",
    )


@router.get("/policies")
async def list_policies() -> Dict[str, object]:
    """List currently ingested policies."""
    return {
        "policies": list(app_state.policy_meta.values()),
        "total_chunks": len(app_state.vector_store.chunks),
    }


@router.get("/document/page/{policy_id}/{page_num}", response_model=DocumentPageResponse)
async def get_document_page(
    policy_id: str,
    page_num: int,
    clause_id: Optional[str] = Query(default=None, description="Optional clause_id to highlight"),
) -> DocumentPageResponse:
    """Return raw page text and highlighted cited character spans for the Citation Inspector."""
    pages = app_state.pages_by_policy.get(policy_id)
    if not pages:
        raise HTTPException(status_code=404, detail=f"Policy '{policy_id}' not found.")
    page_doc = pages.get(page_num)
    if not page_doc:
        raise HTTPException(status_code=404, detail=f"Page {page_num} not found in policy '{policy_id}'.")

    highlighted_spans: List[HighlightSpan] = []
    for chunk in page_doc.chunks:
        if clause_id is None or chunk.clause_id == clause_id:
            highlighted_spans.append(
                HighlightSpan(
                    character_start=chunk.character_start,
                    character_end=chunk.character_end,
                    clause_id=chunk.clause_id,
                    quote=chunk.text[:160],
                )
            )

    return DocumentPageResponse(
        policy_id=page_doc.policy_id,
        policy_name=page_doc.policy_name,
        page_number=page_doc.page_number,
        total_pages=len(pages),
        raw_text=page_doc.raw_text,
        highlighted_spans=highlighted_spans,
    )
