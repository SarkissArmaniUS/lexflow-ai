# LexFlow AI Architecture

## Components
- **apps/web**: admin panel on Next.js + TypeScript: documents, requests, reviews, audit log.
- **services/api**: FastAPI: REST, tenants, request routing, audit log.
- **services/agents**: LangGraph: Orchestrator, Document, Legal, Research, Verification, Human Review.
- **knowledge/demo**: fictional documents for the demo.
- **infrastructure/docker**: PostgreSQL with pgvector (connected at the database stage).

## Inputs and outputs
| Module | Input | Output | Skeleton status |
|---|---|---|---|
| Document upload | PDF/DOCX, tenant | Document record, version 1 | Done; text extraction is TODO (DocParseAI) |
| Editing | New text | New version, audit entry | Done |
| Client requests | Form + consent | Request with consent metadata | Done |
| Contract review | Task + document IDs | Report, status "awaiting lawyer" | Placeholder graph |
| Lawyer decision | approve/reject + comment | Final status, audit entry | Done |
| Audit log | Any action | Entries for the tenant | Done (in memory) |

## Principles
1. **Tenant isolation.** The tenant comes from the header and is validated. A document from another tenant returns 404.
2. **Human in the loop.** A review is not final without a lawyer's decision.
3. **Policy-based routing.** A tenant with `local_only` never sends data to the cloud. When in doubt, the route is local.
4. **Audit log.** Every action is recorded with actor, time and route.

## Not implemented yet
- PostgreSQL instead of memory, and Row-Level Security.
- Text extraction via DocParseAI.
- Real agent nodes and quote verification.
- `interrupt()` in LangGraph to wait for the lawyer.
- Ollama connection on the local model (last step).
