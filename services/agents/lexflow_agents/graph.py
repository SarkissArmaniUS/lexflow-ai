"""LexFlow agent graph. Placeholder nodes are marked TODO and return no findings.

Orchestrator -> Document -> Legal -> Research -> Verification -> Human Review.
Human Review stays the last step: the report is not final without a lawyer's decision.
"""
from typing import TypedDict

from langgraph.graph import END, StateGraph


class ReviewState(TypedDict, total=False):
    tenant: str
    task: str
    document_ids: list[str]
    plan: list[str]
    findings: list[dict]
    status: str


PLAN = ["document_extraction", "legal_analysis", "research", "verification", "human_review"]


def orchestrator(state: ReviewState) -> dict:
    return {"plan": PLAN}


def document_agent(state: ReviewState) -> dict:
    # TODO: extract terms via DocParseAI
    return {}


def legal_agent(state: ReviewState) -> dict:
    # TODO: detect disputed clauses and contradictions between documents
    return {}


def research_agent(state: ReviewState) -> dict:
    # TODO: search legal norms in official sources, recording the check date
    return {}


def verification_agent(state: ReviewState) -> dict:
    # TODO: check that every quote exists in the document text
    return {"findings": []}


def human_review(state: ReviewState) -> dict:
    # TODO: use interrupt() in LangGraph to wait for the lawyer's decision
    return {"status": "awaiting_human_approval"}


def build_graph():
    g = StateGraph(ReviewState)
    nodes = [
        ("orchestrator", orchestrator),
        ("document_agent", document_agent),
        ("legal_agent", legal_agent),
        ("research_agent", research_agent),
        ("verification_agent", verification_agent),
        ("human_review", human_review),
    ]
    for name, fn in nodes:
        g.add_node(name, fn)
    g.set_entry_point("orchestrator")
    for (a, _), (b, _) in zip(nodes, nodes[1:]):
        g.add_edge(a, b)
    g.add_edge("human_review", END)
    return g.compile()


def run_review(tenant: str, task: str, document_ids: list[str]) -> dict:
    out = build_graph().invoke({"tenant": tenant, "task": task, "document_ids": document_ids})
    return {
        "plan": out.get("plan", []),
        "findings": out.get("findings", []),
        "status": out.get("status", "awaiting_human_approval"),
    }
