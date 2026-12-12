# LexFlow AI

An agent-based system for law firm document work: upload contracts, extract numbered clauses, run an AI review where every finding must quote the document, and let a lawyer approve or reject the result.

> Status: working demo of one review path. Demo data is fictional. Output is not legal advice and must be verified by a lawyer.

## What works now
1. Upload a PDF, DOCX, TXT or MD contract. Numbered clauses are extracted with page numbers.
2. Select documents and run a review. The analysis model (Gemini) proposes findings.
3. Verification in code: every quote must appear in the cited clause, otherwise the finding is rejected.
4. Second model check (Claude): confirms that the clause supports the finding.
5. A lawyer approves or rejects the review. The decision is written to the audit log.
6. Tenant isolation: another tenant's documents return 404.

Not yet: research against official legal sources, PostgreSQL with RLS, local model (Ollama).

## Structure
```
apps/web            Next.js + TypeScript (admin panel)
services/api        FastAPI: REST, tenants, routing, ingest, LLM clients
services/agents     LangGraph review graph
knowledge/demo      fictional documents
infrastructure      Docker (PostgreSQL + pgvector, next stage)
docs                architecture
```

## Setup

### 1. Keys
Get a free Gemini key at https://aistudio.google.com/apikey and an Anthropic key in the Anthropic Console. Put both in the root `.env` (see `.env.example`). Never commit `.env`.

### 2. Backend
```bash
cp .env.example .env                 # at the project root, then fill in the keys
cd services/api
python3.12 -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install -e ../agents
uvicorn app.main:app --reload --port 8000
pytest
```

### 3. Frontend
```bash
cd apps/web
npm install
printf 'NEXT_PUBLIC_API_URL=http://localhost:8000\nNEXT_PUBLIC_TENANT_ID=demo-law-firm\n' > .env.local
npm run dev
```
Open http://localhost:3000, go to Documents, upload `knowledge/demo/contractor-agreement-demo.md`, then run a review on the Agent reviews page.

## Models and privacy
- **Analysis: Gemini.** Same approach as DocParseAI (model fallback via `GEMINI_MODELS`). Free-tier content may be used by Google, so use fictional documents only.
- **Verification: Claude Haiku.** Short, targeted checks. Two different providers reduce the chance that one model grades its own output.
- **Routing.** Only tenants marked `cloud_allowed` in `services/api/app/store.py` and only with `CLOUD_LLM_ENABLED=true` use cloud models. Content that looks like personal data is routed local. `local_only` tenants get HTTP 501 until the local model is connected.

## Tests
- Unknown tenant gets 403. Another tenant's document is not visible.
- Consent is required for client requests.
- Only quotes found in the cited clause survive verification.
- A review waits for the lawyer's decision.
- A `local_only` tenant gets 501.

## Next
See `docs/architecture.md`, section "Not implemented yet".
