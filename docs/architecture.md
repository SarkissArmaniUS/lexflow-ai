# LexFlow AI Architecture

## Components
- **apps/web**: admin panel on Next.js + TypeScript: documents, reviews, requests, audit log.
- **services/api**: FastAPI: REST, tenants, routing, document ingest, LLM clients, audit log.
- **services/agents**: LangGraph review graph: Orchestrator, Document, Legal, Research (placeholder), Verification, Human Review.
- **knowledge/demo**: fictional documents for the demo.
- **infrastructure/docker**: PostgreSQL with pgvector (next stage).

## Review flow
1. Upload: text is extracted from PDF, DOCX, TXT or MD. Numbered clauses are stored with page numbers.
2. Orchestrator builds the plan. Document agent prepares clause context with IDs.
3. Legal agent (Gemini) returns findings as JSON, each with document ID, clause ref and a quote.
4. Verification (code): the quote must appear in the cited clause. Otherwise the finding is rejected with a reason.
5. Optional verification (Claude Haiku, off by default): confirms the clause supports the finding. Unsupported findings are rejected.
6. Human review: the graph pauses with LangGraph `interrupt()` in status "awaiting_human_approval". The lawyer's decision resumes it, and the decision is written to the audit log.

## Inputs and outputs
| Module | Input | Output | Status |
|---|---|---|---|
| Document upload | PDF/DOCX/TXT/MD, tenant | Clauses with numbers and pages | Done |
| Editing | New text | New version, re-parsed clauses | Done |
| Contract review | Task + document IDs | Verified findings, rejected findings, status | Done (one path) |
| Lawyer decision | approve/reject + reviewer | Final status, audit entry | Done |
| Client requests | Form + consent | Request with consent metadata | Done |
| Audit log | Any action | Entries per tenant | Done (in memory) |

## Principles
1. **Tenant isolation.** The tenant comes from the header and is validated. Another tenant's document returns 404.
2. **Quotes or nothing.** A finding without a quote that exists in the clause is rejected.
3. **Two providers, optional second check.** Analysis uses Gemini. A second model (Claude) can be enabled per review and is off by default to save cost.
4. **Human in the loop.** A review is not final without a lawyer's decision.
5. **Policy-based routing.** `local_only` tenants never reach cloud models. When in doubt, the route is local.
6. **Audit log.** Every action is recorded with actor, time and route.

## Not implemented yet
- Research agent: official sources, edition check, check dates.
- PostgreSQL instead of memory, and Row-Level Security.
- Local model (Ollama) for `local_only` tenants.
