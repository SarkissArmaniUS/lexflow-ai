# Demo script (3–5 minutes)

Goal: show that this is an engineering system, not a prompt wrapper. Each step shows a control:
a quote check in code, a human decision, a research check, tenant isolation in the database.

Before recording: `docker compose -f infrastructure/docker/docker-compose.yml up -d`, then `npm run dev`.
Use only the fictional files in `knowledge/demo/`.

## 1. Context (30 s)
- "Lawyers upload contracts. Agents find risks. Every risk must quote the document, and a lawyer decides."
- Show `docs/architecture.md`: components, review flow, principles.

## 2. Upload (30 s)
- Documents page. Upload `contractor-agreement-demo.md` and `nda-demo.md`.
- Point out: numbered clauses are extracted, with page numbers.

## 3. Review with two documents (90 s)
- Reviews page. Task: "Review the contract for IP ownership and confidentiality risks."
- Tick both documents. Run review.
- Point out: the findings table with severity, clause, quote and checks.
- Point out: "quote_matched" means the code found the quote in the clause. Invented quotes are rejected, and the review shows the count.
- Point out the research line: the cited article was found in the official text, with the check date.

## 4. Lawyer decision (30 s)
- Enter the reviewer name, click Approve.
- Show the "Decision" line and the Audit log entry `review.approve`.
- Point out: the graph was paused with LangGraph `interrupt()` until this click.

## 5. Tenant isolation (45 s)
- Terminal: `npm run check`, and point at the RLS tests.
- Say: "The API role cannot see another tenant's rows, even with a direct SQL query. This is enforced in PostgreSQL, not only in the code."

## 6. Limits and next steps (30 s)
- Say what is not done: local model for `local_only` clients (it returns 501 with the reason today).
- Say that a paused review is kept in PostgreSQL, so it survives a restart of the API.
- Say that the demo data is fictional, and that output is not legal advice.
