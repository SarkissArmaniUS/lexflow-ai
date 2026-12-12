# LexFlow AI

An agent-based system for law firm document work: upload, editing, client intake, AI-assisted contract review and lawyer approval.

> Status: skeleton. All demo data is fictional. Output is not legal advice and must be verified by a lawyer.

## Structure
```
apps/web            Next.js + TypeScript (admin panel)
services/api       FastAPI (REST, tenants, audit log)
services/agents    LangGraph (agent graph)
knowledge/demo     fictional documents
infrastructure     Docker (PostgreSQL + pgvector)
docs               architecture
```

## Run

### API
```bash
cd services/api
python3.12 -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install -e ../agents
uvicorn app.main:app --reload --port 8000
pytest
```

### Frontend
```bash
cd apps/web
npm install
cp ../../.env.example .env.local
npm run dev
```
Open http://localhost:3000.

### Database (next stage)
```bash
cd infrastructure/docker
docker compose up -d
```

## What the tests check
- An unknown tenant gets 403.
- A document from another tenant cannot be edited or reviewed.
- A client request without consent is rejected.
- A review waits for a lawyer's decision and is never finalized automatically.

## Next
See `docs/architecture.md`, section "Not implemented yet".
