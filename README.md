# Enterprise Graph-RAG & Citation Copilot

An end-to-end AI application and executive 3-pane workspace for automated policy PDF parsing, NetworkX directed graph traversal (custom BFS/DFS), hybrid vector + graph Reciprocal Rank Fusion (RRF), verifiable page-level source citations, and zero-hallucination guardrails.

## Architecture

- **Backend (`backend/`)**: Python 3.11+, FastAPI, Pydantic v2, NetworkX (`DiGraph` + explicit Adjacency Lists), PyPDF & ReportLab seeder, NumPy deterministic embeddings, PyTest + HTTPX.
- **Frontend (`frontend/`)**: React 18, Vite, Tailwind CSS (Obsidian Dark executive theme), Lucide Icons, Cytoscape.js, Zustand.

## Quickstart

### 1. Backend
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Run the test suite:
```bash
cd backend
pytest -v
```

### 2. Frontend
```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser. The backend auto-seeds `master_service_agreement.pdf` and `data_privacy_sla.pdf` on cold start.

### 3. Docker (Backend)
```bash
cd backend
docker build -t enterprise-graph-rag-backend .
docker run -p 8000:8000 enterprise-graph-rag-backend
```
