# LexFlow AI

# Legal

An agent-based system for law firm document work: upload contracts, extract numbered clauses, run an AI review where every finding must quote the document, and let a lawyer approve or reject the result.

> Status: working demo of one review path. Demo data is fictional. Output is not legal advice and must be verified by a lawyer.

## What works now
1. Upload a PDF, DOCX, TXT or MD contract. Numbered clauses are extracted with page numbers.
2. Select one or more documents and run a review. The analysis model (Gemini) proposes findings. With several documents it also compares them and can report a conflict between clauses.
3. Research: if a finding cites a statute article (GDPR, US Copyright Act), the code checks that the article exists in the official text. The check date and an excerpt are shown. A missing or unreachable source is marked, and the review still runs.
4. Verification in code: every quote must appear in the cited clause, otherwise the finding is rejected.
5. Optional second check with Claude Haiku: confirms that the clause supports the finding. Off by default.
6. The review pauses (LangGraph `interrupt()`) until a lawyer approves or rejects it. The paused state is stored in PostgreSQL, so it survives an API restart. The decision is written to the audit log.
7. Tenant isolation in PostgreSQL: Row-Level Security returns only the current tenant's rows, even for a direct SQL query. The API role cannot bypass it, and the audit log is append-only.

Not yet: local model (Ollama). The official-source fetch is tested with fake text so far; a live run is still to be done.

## Demo
A 3–5 minute walkthrough script is in `docs/demo-script.md`. The screenshots go in `docs/screenshots/`.

## Structure
```
apps/web            Next.js + TypeScript (admin panel)
services/api        FastAPI: REST, tenants, routing, ingest, LLM clients
services/agents     LangGraph review graph
knowledge/demo      fictional documents
infrastructure      Docker Compose (PostgreSQL 16 + pgvector) and db/init.sql (schema, RLS)
docs                architecture
```

## Setup

### 1. Keys
Get a free Gemini key at https://aistudio.google.com/apikey and, optionally, an Anthropic key in the Anthropic Console. Copy `.env.example` to `.env` at the project root and fill in the keys. `.env` is ignored by git. The backend reads `.env` (or `.env.local`, if you prefer that name) from the root, and `npm run dev` passes the `NEXT_PUBLIC_*` values to the frontend. Restart `npm run dev` after every change to these files.

If a review returns HTTP 501, the response says why: cloud models are disabled (`CLOUD_LLM_ENABLED=true` is missing) or the tenant is `local_only`.

### 2. One-time install
```bash
cd services/api
python3.12 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install -e ../agents
cd ../../apps/web
npm install
cd ../..
```
After you pull new changes, run `pip install -r requirements.txt` again: dependencies can change.

### 3. Run everything
```bash
docker compose -f infrastructure/docker/docker-compose.yml up -d   # PostgreSQL; schema is created on first start
npm run dev       # backend first, waits for /health, then frontend
npm run check     # backend tests (need the database from docker compose) and frontend type check
```
Open http://localhost:3000. The API docs are at http://localhost:8000/docs.

### Why one command, and why a script instead of an IDE plugin
- **A fixed delay is not a readiness check.** `npm run dev` starts the API and polls `/health` until it answers. Only then does the frontend start, so the UI never calls an API that is not up yet.
- **The script is part of the repository.** Anyone who clones the project, on Mac, Windows or CI, gets the same start-up. An IDE plugin only helps people who use that IDE.
- **Failures are explained.** A missing virtualenv, an old Python, or missing frontend dependencies print the exact fix instead of a stack trace.
- **Dependencies stay minimal.** The script uses only Node built-ins. No extra packages to maintain.
- **It is deliberately small.** It does not replace understanding the two services. Each one still runs on its own, and the script only orchestrates them.

## Troubleshooting
- **"Database is not reachable"**: PostgreSQL is not running. Start Docker Desktop, then run `docker compose -f infrastructure/docker/docker-compose.yml up -d`.
- **Port 5432 already in use**: a local PostgreSQL is running on your Mac. Stop it, or change the port mapping in `infrastructure/docker/docker-compose.yml` and `DATABASE_URL`. Otherwise the API may connect to the wrong database.
- **Schema changed but tables look old**: the SQL files in `infrastructure/db` run only when the database volume is created. Run `docker compose -f infrastructure/docker/docker-compose.yml down -v`, then `up -d` again. This deletes local data.
- **Upgrading an existing database** (after the checkpoints step): run once `docker compose -f infrastructure/docker/docker-compose.yml exec -T postgres psql -U lexflow -d lexflow -f /docker-entrypoint-initdb.d/02-checkpoints.sql`. Local data is kept.
- **`docker: command not found`**: install Docker Desktop and restart the terminal.

## Models, choice and cost

| Step | Model | Default | Cost |
|---|---|---|---|
| Analysis (findings) | Gemini (`GEMINI_MODELS`) | always on | free tier, no card needed |
| Quote check | code, no model | always on | free |
| Second check | Claude Haiku (`CLAUDE_MODEL`) | off, checkbox on the review page | paid, about $0.00005 per clause check at list price |

- **Gemini only** is the default and the recommended mode for development and tests.
- **Add Claude** for the final demo, when you want to show a second model confirming each finding. It needs `ANTHROPIC_API_KEY` and a positive balance in the Anthropic Console (API is billed separately from Claude Pro).
- Without `ANTHROPIC_API_KEY` the checkbox is refused with HTTP 400. The rest of the review still works.
- A $5 balance covers many reviews. Check actual spend in the Console after the first runs.

**Privacy.** Gemini's free tier may let Google use submitted content. Use fictional documents only. Routing: only tenants marked `cloud_allowed` in `services/api/app/store.py`, and only with `CLOUD_LLM_ENABLED=true`, reach cloud models. Content that looks like personal data is routed local. `local_only` tenants get HTTP 501 until the local model is connected.

## Tests
- Unknown tenant gets 403. Another tenant's document is not visible.
- Consent is required for client requests.
- Only quotes found in the cited clause survive verification. A cross-document conflict survives only if both quotes are found.
- A real PDF (fictional contract in `services/api/tests/fixtures`) yields numbered clauses.
- A review waits for the lawyer's decision. Approve and reject resume the paused graph; a second decision is refused.
- A paused review survives an API restart: its state is read back from PostgreSQL.
- A `local_only` tenant gets 501.
- Research: a cited article is found, missing, or its source is unavailable (fake text, no network).
- RLS (tests/test_rls.py): without a tenant context no rows are visible; another tenant's rows stay hidden even with an explicit filter; inserts for another tenant are refused; the API role cannot delete audit entries.

## Next
See `docs/architecture.md`, section "Not implemented yet".
