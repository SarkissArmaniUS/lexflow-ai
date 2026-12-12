"""LexFlow review graph.

Orchestrator -> Document -> Legal -> Research -> Verification -> Human Review.

The analysis model proposes findings. Verification checks every quote against the
cited clause in code, then asks a second model to confirm support. Nothing is final
until a lawyer decides: the graph pauses with interrupt() and resumes with the decision.
Research checks the cited statute article against the official text (see sources.py),
recording the source, the check date and an excerpt. It does not decide whether the law applies.
"""
import json
import re
from typing import Callable, Optional, TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph
from langgraph.types import Command, interrupt

from lexflow_agents import sources

PLAN = ["document_extraction", "legal_analysis", "research", "verification", "human_review"]


LEGAL_PROMPT = """You are reviewing contracts for a law firm. Task: {task}

Use ONLY the clauses below. Do not invent terms. If an expected term is missing,
report it with clause_ref and quote set to null.
For each issue, copy the quote character for character from the clause text and give
its document_id and clause_ref.
If a finding rests on a statute, set "legal_basis" to {{"source_id": "...", "article": "..."}}
using only these source IDs: {sources}. Otherwise set it to null.
If several documents are given, also compare them with each other. When one document
grants a right or sets an obligation that another document contradicts or leaves
unaddressed (for example, a licence to work product in one document and no ownership
terms in another), report it as a finding and fill "conflict_with" with the other
document's document_id, clause_ref and a quote copied character for character from
that clause. Otherwise set "conflict_with" to null.

Return JSON only, in this shape:
{{"findings": [{{"title": "...", "severity": "high|medium|low", "document_id": "...", "clause_ref": "...", "quote": "...", "conflict_with": null, "legal_basis": null, "explanation": "..."}}]}}

Clauses:
{context}
"""

VERIFY_PROMPT = """Does the clause below support the finding? Answer JSON only:
{{"supported": true or false, "reason": "..."}}

Clause: {clause}
Finding: {finding}
"""


class ReviewState(TypedDict, total=False):
    task: str
    documents: list[dict]
    context: str
    raw_findings: list[dict]
    findings: list[dict]
    rejected: list[dict]
    plan: list[str]
    status: str
    decision: dict


def _parse_json(text: str):
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    return json.loads(cleaned)


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def _research_basis(basis: dict) -> dict:
    """Checks that the cited article exists in the official text. Failures are recorded, not raised."""
    source_id = basis.get("source_id")
    article = str(basis.get("article", ""))
    if source_id not in sources.SOURCES:
        return {"status": "unknown_source", "source_id": source_id, "article": article}
    try:
        source = sources.load_source(source_id)
    except Exception as e:  # network, HTTP or parse error: the review still runs
        return {"status": "source_unavailable", "source_id": source_id, "article": article,
                "error": type(e).__name__}
    excerpt = sources.find_article(source, article)
    return {"status": "found" if excerpt else "not_found", "source_id": source_id,
            "title": source["title"], "url": source["url"], "checked_at": source["checked_at"],
            "article": article, "excerpt": excerpt}


def build_graph(analyze: Callable[[str], str], verify: Optional[Callable[[str], str]], checkpointer=None):
    def orchestrator(state: ReviewState) -> dict:
        return {"plan": PLAN}

    def document_agent(state: ReviewState) -> dict:
        lines = [
            f'[document_id={d["id"]} title="{d["title"]}" clause={c["ref"]} page={c["page"]}] {c["text"]}'
            for d in state["documents"]
            for c in d["clauses"]
        ]
        return {"context": "\n".join(lines)}

    def legal_agent(state: ReviewState) -> dict:
        source_list = ", ".join(f'{k} ({v["title"]})' for k, v in sources.SOURCES.items())
        data = _parse_json(analyze(LEGAL_PROMPT.format(task=state["task"], context=state["context"],
                                                       sources=source_list)))
        return {"raw_findings": data.get("findings", [])}

    def research_agent(state: ReviewState) -> dict:
        findings = []
        for raw in state.get("raw_findings", []):
            item = dict(raw)
            if raw.get("legal_basis"):
                item["research"] = _research_basis(raw["legal_basis"])
            findings.append(item)
        return {"raw_findings": findings}

    def verification_agent(state: ReviewState) -> dict:
        clauses = {(d["id"], c["ref"]): c["text"] for d in state["documents"] for c in d["clauses"]}
        findings: list[dict] = []
        rejected: list[dict] = []
        for raw in state.get("raw_findings", []):
            item = dict(raw)
            quote = raw.get("quote")
            if quote is None:
                # Missing-term finding: nothing to quote, so it is shown as not quote-checked
                item["verification"] = "missing_term_not_quote_checked"
                findings.append(item)
                continue
            clause_text = clauses.get((raw.get("document_id"), raw.get("clause_ref")))
            if clause_text is None:
                rejected.append({**raw, "reason": "clause reference not found in the documents"})
                continue
            if _norm(quote) not in _norm(clause_text):
                rejected.append({**raw, "reason": "quote does not appear in the cited clause"})
                continue
            conflict = raw.get("conflict_with")
            if conflict:
                other = clauses.get((conflict.get("document_id"), conflict.get("clause_ref")))
                if other is None or not conflict.get("quote") or _norm(conflict["quote"]) not in _norm(other):
                    rejected.append({**raw, "reason": "conflict quote does not appear in the cited clause"})
                    continue
            item["verification"] = "quote_matched"
            if verify is None:
                # Second check is optional (paid). Quote check above still ran.
                item["second_model"] = "not_run"
                findings.append(item)
                continue
            try:
                check = _parse_json(verify(VERIFY_PROMPT.format(clause=clause_text,
                                                                 finding=raw.get("explanation", ""))))
            except Exception:
                item["second_model"] = "unavailable"
                findings.append(item)
                continue
            if not check.get("supported"):
                item["second_model"] = "not_supported"
                rejected.append({**item, "reason": "second model: clause does not support the finding"})
                continue
            item["second_model"] = "supported"
            findings.append(item)
        return {"findings": findings, "rejected": rejected}

    def human_review(state: ReviewState) -> dict:
        # Pause the graph here until the lawyer decides (see resume_review).
        decision = interrupt({"status": "awaiting_human_approval"})
        status = "approved" if decision.get("decision") == "approve" else "rejected"
        return {"status": status, "decision": decision}

    graph = StateGraph(ReviewState)
    nodes = [
        ("orchestrator", orchestrator),
        ("document_agent", document_agent),
        ("legal_agent", legal_agent),
        ("research_agent", research_agent),
        ("verification_agent", verification_agent),
        ("human_review", human_review),
    ]
    for name, fn in nodes:
        graph.add_node(name, fn)
    graph.set_entry_point("orchestrator")
    for (a, _), (b, _) in zip(nodes, nodes[1:]):
        graph.add_edge(a, b)
    graph.add_edge("human_review", END)
    # The API passes a PostgreSQL checkpointer, so a paused review survives an API restart.
    # MemorySaver is only the default for unit tests and scripts.
    return graph.compile(checkpointer=checkpointer or MemorySaver())


def _summary(out: dict, status: str) -> dict:
    return {
        "plan": out.get("plan", []),
        "findings": out.get("findings", []),
        "rejected": out.get("rejected", []),
        "status": status,
        "decision": out.get("decision"),
    }


def run_review(task: str, documents: list[dict], analyze, verify=None, thread_id: str = "",
               checkpointer=None) -> dict:
    graph = build_graph(analyze, verify, checkpointer)
    out = graph.invoke({"task": task, "documents": documents}, {"configurable": {"thread_id": thread_id}})
    if "__interrupt__" in out:
        return _summary(out, "awaiting_human_approval")
    return _summary(out, out.get("status", ""))


def resume_review(thread_id: str, decision: dict, analyze=None, verify=None, checkpointer=None) -> dict:
    # Nodes before the pause are not run again; the saved state is continued.
    graph = build_graph(analyze or (lambda prompt: ""), verify, checkpointer)
    config = {"configurable": {"thread_id": thread_id}}
    if not graph.get_state(config).next:  # nothing is paused under this id (e.g. after a restart)
        raise LookupError(f"no paused review for thread {thread_id}")
    out = graph.invoke(Command(resume=decision), config)
    return _summary(out, out.get("status", ""))
