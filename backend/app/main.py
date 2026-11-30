"""FastAPI application entrypoint for Enterprise Graph-RAG & Citation Copilot."""

from contextlib import asynccontextmanager
from typing import Dict

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import routes_graph, routes_ingest, routes_query
from app.core.config import settings
from app.core.logging import logger
from app.services.state import app_state


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Auto-seed and ingest sample policy PDFs on cold start."""
    logger.info("Starting %s v%s", settings.APP_NAME, settings.APP_VERSION)
    app_state.seed_and_ingest_defaults(reset_existing=False)
    yield
    logger.info("Shutting down %s", settings.APP_NAME)


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(routes_ingest.router, prefix=settings.API_V1_PREFIX)
app.include_router(routes_query.router, prefix=settings.API_V1_PREFIX)
app.include_router(routes_graph.router, prefix=settings.API_V1_PREFIX)


@app.get(f"{settings.API_V1_PREFIX}/health")
async def health_check() -> Dict[str, object]:
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "policies_loaded": len(app_state.policy_meta),
        "nodes": len(app_state.graph_engine.nodes_by_id),
        "edges": len(app_state.graph_engine.edges),
    }
