"use client";

import { FormEvent, useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";

type Doc = { id: string; title: string };
type Finding = {
  title: string;
  severity: string;
  document_id?: string;
  clause_ref?: string | null;
  quote?: string | null;
  explanation?: string;
  verification?: string;
  second_model?: string;
  reason?: string;
  research?: {
    status: string;
    title?: string;
    source_id?: string;
    article?: string;
    checked_at?: string;
  };
};
type Review = {
  id: string;
  task: string;
  status: string;
  route: string;
  plan: string[];
  findings: Finding[];
  rejected: Finding[];
  models: Record<string, string>;
  decision: { by: string; decision: string; at: string } | null;
};

export default function ReviewsPage() {
  const [docs, setDocs] = useState<Doc[]>([]);
  const [reviews, setReviews] = useState<Review[]>([]);
  const [selected, setSelected] = useState<string[]>([]);
  const [task, setTask] = useState("Review the contract for IP ownership and confidentiality risks.");
  const [reviewer, setReviewer] = useState("Reviewer");
  const [secondCheck, setSecondCheck] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = async () => {
    try {
      setDocs(await apiFetch<Doc[]>("/documents"));
      setReviews(await apiFetch<Review[]>("/reviews"));
    } catch (e) {
      setError(String(e));
    }
  };
  useEffect(() => { load(); }, []);

  const toggle = (id: string) =>
    setSelected((s) => (s.includes(id) ? s.filter((x) => x !== id) : [...s, id]));

  async function run(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await apiFetch("/reviews", {
        method: "POST",
        body: JSON.stringify({ task, document_ids: selected, second_check: secondCheck }),
      });
      setSelected([]);
      await load();
    } catch (err) {
      setError(String(err));
    } finally {
      setBusy(false);
    }
  }

  async function decide(id: string, decision: "approve" | "reject") {
    setError(null);
    try {
      await apiFetch(`/reviews/${id}/decision`, {
        method: "POST",
        body: JSON.stringify({ reviewer, decision }),
      });
      await load();
    } catch (err) {
      setError(String(err));
    }
  }

  return (
    <>
      <h1>Agent reviews</h1>
      {error && <p className="error">{error}</p>}

      <form className="card" onSubmit={run}>
        <textarea value={task} onChange={(e) => setTask(e.target.value)} rows={2} />
        <p className="muted">Analysis model: Gemini (free tier). Select documents:</p>
        {docs.map((d) => (
          <label key={d.id} style={{ display: "block" }}>
            <input type="checkbox" style={{ width: "auto" }}
              checked={selected.includes(d.id)} onChange={() => toggle(d.id)} /> {d.title}
          </label>
        ))}
        <label style={{ display: "block", marginTop: 8 }}>
          <input type="checkbox" style={{ width: "auto" }}
            checked={secondCheck} onChange={(e) => setSecondCheck(e.target.checked)} /> Second check with Claude Haiku (paid, a few cents per review)
        </label>
        <button type="submit" disabled={busy || selected.length === 0}>
          {busy ? "Running agents..." : "Run review"}
        </button>
      </form>

      {reviews.map((r) => (
        <div className="card" key={r.id}>
          <h3>{r.task}</h3>
          <p className="muted">
            Status: {r.status} · Route: {r.route} · Models: analysis {r.models.analysis}, verification {r.models.verification}
          </p>
          <p className="muted">Plan: {r.plan.join(" → ")}</p>
          {r.decision && (
            <p style={{ fontWeight: 600 }}>
              Decision: {r.decision.decision} by {r.decision.by} at {new Date(r.decision.at).toLocaleString()}
            </p>
          )}
          <table>
            <thead><tr><th>Severity</th><th>Issue</th><th>Clause</th><th>Quote</th><th>Checks</th></tr></thead>
            <tbody>
              {r.findings.map((f, i) => (
                <tr key={i}>
                  <td>{f.severity}</td>
                  <td>{f.title}<br /><span className="muted">{f.explanation}</span>
                    {f.research && (
                      <span className="muted"><br />
                        Legal basis: {f.research.title ?? f.research.source_id}, article {f.research.article}:{" "}
                        {f.research.status === "found" ? "found in official text" : f.research.status === "not_found" ? "NOT found in official text" : f.research.status}
                        {f.research.checked_at ? ` (checked ${new Date(f.research.checked_at).toLocaleDateString()})` : ""}
                      </span>
                    )}
                  </td>
                  <td>{f.clause_ref ?? "missing"}</td>
                  <td>{f.quote ? `"${f.quote}"` : "—"}</td>
                  <td>{f.verification} / {f.second_model ?? "n/a"}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {r.rejected.length > 0 && (
            <details>
              <summary>Rejected by verification ({r.rejected.length})</summary>
              <ul>
                {r.rejected.map((f, i) => (
                  <li key={i}>{f.title}: {f.reason}</li>
                ))}
              </ul>
            </details>
          )}
          {r.status === "awaiting_human_approval" && (
            <div style={{ marginTop: 12 }}>
              <input value={reviewer} onChange={(e) => setReviewer(e.target.value)} placeholder="Reviewer name" />
              <button onClick={() => decide(r.id, "approve")}>Approve</button>{" "}
              <button onClick={() => decide(r.id, "reject")}>Reject</button>
            </div>
          )}
        </div>
      ))}
    </>
  );
}
