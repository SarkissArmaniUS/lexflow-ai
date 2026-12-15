# LexFlow AI

An agent-based system for law firm document work. Upload contracts, extract numbered clauses, run an AI review where every finding must quote the document, and let a lawyer approve or reject the result.

> **Status:** working demo of one review path. All demo data is fictional. The output is not legal advice and must be verified by a lawyer.

## Highlights

- **Quotes or nothing.** Every finding must quote text that actually appears in the cited clause. The check runs in code, not in the model. Findings without a verifiable quote are rejected.
- **Human in the loop.** A review pauses with LangGraph `interrupt()` until a lawyer approves or rejects it. The paused state is stored in PostgreSQL, so it survives an API restart.
- **Official-source check.** If a finding cites a statute article (GDPR, US Copyright Act), the code looks for that article in the official text and records the check date and an excerpt. A missing or unreachable source is marked, and the review still runs.
- **Tenant isolation in the database.** PostgreSQL Row-Level Security returns only the current tenant's rows, even for a direct SQL query. The API role cannot bypass it, and the audit log is append-only.
- **Privacy routing.** Tenants marked `local_only` never reach cloud models. Content that looks like personal data is routed locally.

## What works now

1. Upload a PDF, DOCX, TXT or MD contract. Numbered clauses are extracted with page numbers.
2. Select one or more documents and run a review. The analysis model (Gemini) proposes findings. With several documents, it also compares them and can report a conflict between clauses.
3. Research: a cited article is checked against the official text, with the check date and an excerpt.
4. Verification in code: every quote must appear in the cited clause, otherwise the finding is rejected.
5. Optional second check with Claude Haiku, which confirms that the clause supports the finding. Off by default.
6. The lawyer's decision resumes the paused graph. The decision is written to the audit log.
7. Tenant isolation and the append-only audit log are enforced by PostgreSQL.

**Not yet:** a local model (Ollama) for `local_only` tenants. Such tenants receive HTTP 501 with the reason. Live fetching of the official sources is tested with fake text; a live run is still to be done.

## Architecture

```
Upload → Orchestrator → Document agent → Legal agent (Gemini)
       → Research (official text) → Verification (code)
       → [optional Claude check] → Human review (interrupt, PostgreSQL checkpoint)
       → Lawyer decision → Audit log
```

| Path | Purpose |
|---|---|
| `apps/web` | Next.js + TypeScript admin panel: documents, reviews, requests, audit log |
| `services/api` | FastAPI: REST API, tenants, privacy routing, document ingest, LLM clients |
| `services/agents` | LangGraph review graph and official-source checks |
| `knowledge/demo` | Fictional documents for the demo |
| `infrastructure` | Docker Compose (PostgreSQL 16 + pgvector) and SQL files: schema, RLS policies, checkpoint tables |
| `docs` | Architecture, demo script, screenshots |

More detail: [`docs/architecture.md`](docs/architecture.md). Demo walkthrough (3–5 minutes): [`docs/demo-script.md`](docs/demo-script.md).

## Stages

The repository history shows how the project was built:

- `stage-1-start`: initial skeleton (Next.js admin panel, FastAPI API, first review path)
- `stage-2-full`: review with cross-document checks, PostgreSQL with Row-Level Security, official-source research, health checks
- `main`: pause state in PostgreSQL, article normalization for official sources, tests

To look at a stage: `git checkout stage-2-full`.

## Quick start

### Requirements
- Python 3.12
- Node.js 20+
- Docker Desktop (for PostgreSQL)

### 1. Keys
Get a free Gemini key at https://aistudio.google.com/apikey. Optionally, get an Anthropic key in the Anthropic Console.

Copy `.env.example` to `.env.local` in the project root and fill in the keys. `.env.local` is ignored by git. Set `CLOUD_LLM_ENABLED=true` to allow cloud models. Restart `npm run dev` after every change to these files.

If a review returns HTTP 501, the response says why: cloud models are disabled, or the tenant is `local_only`.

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

### 3. Run
```bash
docker compose -f infrastructure/docker/docker-compose.yml up -d   # PostgreSQL; schema is created on first start
npm run dev       # starts the API, waits for /health, then starts the frontend
npm run check     # backend tests (need the database) and frontend type check
```

Open http://localhost:3000. The API docs are at http://localhost:8000/docs.

### Why one command instead of an IDE setup
- **A fixed delay is not a readiness check.** `npm run dev` polls `/health` until the API answers. Only then does the frontend start.
- **The script is part of the repository.** Anyone who clones the project gets the same start-up on Mac, Windows or CI.
- **Failures are explained.** A missing virtualenv, an old Python or missing dependencies print the exact fix instead of a stack trace.
- **Dependencies stay minimal.** The script uses only Node built-ins.

## Troubleshooting

- **"Database is not reachable"**: PostgreSQL is not running. Start Docker Desktop, then run `docker compose -f infrastructure/docker/docker-compose.yml up -d`.
- **Port 5432 already in use**: a local PostgreSQL is running. Stop it, or change the port mapping in `docker-compose.yml` and `DATABASE_URL`.
- **Schema changed but tables look old**: the SQL files in `infrastructure/db` run only when the database volume is created. Run `docker compose -f infrastructure/docker/docker-compose.yml down -v`, then `up -d` again. This deletes local data.
- **Upgrading an existing database** (after the checkpoints step): run once `docker compose -f infrastructure/docker/docker-compose.yml exec -T postgres psql -U lexflow -d lexflow -f /docker-entrypoint-initdb.d/02-checkpoints.sql`. Local data is kept.
- **`docker: command not found`**: install Docker Desktop and restart the terminal.

## Models, choice and cost

| Step | Model | Default | Cost |
|---|---|---|---|
| Analysis (findings) | Gemini | always on | free tier |
| Quote check | code, no model | always on | free |
| Second check | Claude Haiku | off (checkbox on the review page) | paid per use |

- **Gemini only** is the default and the recommended mode for development and tests.
- **Add Claude** if you want a second model to confirm each finding. It needs `ANTHROPIC_API_KEY` and a positive balance in the Anthropic Console. The API is billed separately from Claude Pro.
- Without `ANTHROPIC_API_KEY`, the checkbox is refused with HTTP 400. The rest of the review still works.

**Privacy.** Gemini's free tier may let Google use submitted content. Use fictional documents only.

## Tests

`npm run check` runs 32 backend tests:

- Unknown tenant gets 403. Another tenant's document is not visible.
- Consent is required for client requests.
- Only quotes found in the cited clause survive verification. A cross-document conflict survives only if both quotes are found.
- A real PDF (fictional contract in `services/api/tests/fixtures`) yields numbered clauses.
- A review waits for the lawyer's decision. Approve and reject resume the paused graph. A second decision is refused.
- A paused review survives an API restart: its state is read back from PostgreSQL.
- A `local_only` tenant gets 501.
- Research: a cited article is found, missing, or its source is unavailable (fake text, no network).
- Row-Level Security: without a tenant context no rows are visible; another tenant's rows stay hidden even with an explicit filter; inserts for another tenant are refused; the API role cannot delete audit entries.

## Disclaimer

This is a portfolio project. It uses fictional data, is not a legal product, and its output is not legal advice.

## Demo

A short walkthrough of the full flow: upload, extraction of numbered clauses, review with quote checks, research against the official text, lawyer approval, and the audit log.

<!-- Paste the video link from GitHub's README editor on its own line here -->
https://github.com/user-attachments/assets/[DEMO-VIDEO](https://github.com/user-attachments/assets/3cd6f14e-64af-427e-ad62-111930b3ee50
)
