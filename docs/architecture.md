# LexFlow AI Architecture

## Components
- **apps/web**: admin panel on Next.js + TypeScript: documents, reviews, requests, audit log.
- **services/api**: FastAPI: REST, tenants, routing, document ingest, LLM clients, audit log.
- **services/agents**: LangGraph review graph: Orchestrator, Document, Legal, Research (official text check), Verification, Human Review. Official sources are listed in `lexflow_agents/sources.py`.
- **knowledge/demo**: fictional documents for the demo.
- **infrastructure/db/init.sql**: schema and Row-Level Security policies (runs once, on the first `docker compose up`).
- **infrastructure/docker**: PostgreSQL 16 with pgvector.

## Review flow
1. Upload: text is extracted from PDF, DOCX, TXT or MD. Numbered clauses are stored with page numbers.
2. Orchestrator builds the plan. Document agent prepares clause context with IDs.
3. Legal agent (Gemini) returns findings as JSON, each with document ID, clause ref and a quote.
4. Research: if a finding cites a statute article, the code looks for it in the official text (GDPR, US Copyright Act). The check date, URL and a short excerpt are kept. A missing or unreachable source is recorded, and the review still runs.
5. Verification (code): the quote must appear in the cited clause. Otherwise the finding is rejected with a reason.
6. Optional verification (Claude Haiku, off by default): confirms the clause supports the finding. Unsupported findings are rejected.
7. Human review: the graph pauses with LangGraph `interrupt()` in status "awaiting_human_approval". The lawyer's decision resumes it, and the decision is written to the audit log.

## Inputs and outputs
| Module | Input | Output | Status |
|---|---|---|---|
| Document upload | PDF/DOCX/TXT/MD, tenant | Clauses with numbers and pages | Done |
| Editing | New text | New version, re-parsed clauses | Done |
| Contract review | Task + document IDs | Verified findings, rejected findings, status | Done (one path) |
| Lawyer decision | approve/reject + reviewer | Final status, audit entry | Done |
| Client requests | Form + consent | Request with consent metadata | Done |
| Audit log | Any action | Entries per tenant, append-only | Done (PostgreSQL) |

## Principles
1. **Tenant isolation in the database.** The tenant comes from the header and is validated. Each query runs in a transaction where `app.tenant_id` is set, and PostgreSQL Row-Level Security returns only that tenant's rows. The API role cannot bypass RLS, so a bug in the code does not expose another tenant's data. The audit log is append-only for the API role.
2. **Quotes or nothing.** A finding without a quote that exists in the clause is rejected.
3. **Two providers, optional second check.** Analysis uses Gemini. A second model (Claude) can be enabled per review and is off by default to save cost.
4. **Human in the loop.** A review is not final without a lawyer's decision.
5. **Policy-based routing.** `local_only` tenants never reach cloud models. When in doubt, the route is local.
6. **Audit log.** Every action is recorded with actor, time and route.

## Not implemented yet
- Research checks only that a cited article exists in the official text on the check date. Whether the law applies to the contract is a lawyer's decision.
- Research needs internet access on the first run; sources are cached per process.
- LangGraph checkpoints in PostgreSQL. Paused reviews are kept in process memory, so a review waiting for a lawyer is lost on API restart (the API then says so).
- Local model (Ollama) for `local_only` tenants.
