"use client";

import { FormEvent, useEffect, useState } from "react";
import { apiFetch, apiUpload } from "@/lib/api";

type Version = { version: number; note: string; clauses: { ref: string }[] };
type Doc = { id: string; title: string; versions: Version[] };

export default function DocumentsPage() {
  const [docs, setDocs] = useState<Doc[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = () => apiFetch<Doc[]>("/documents").then(setDocs).catch((e) => setError(String(e)));
  useEffect(() => { load(); }, []);

  async function upload(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const formEl = e.currentTarget; // keep the reference: currentTarget is null after await
    const input = formEl.elements.namedItem("file") as HTMLInputElement;
    const file = input.files?.[0];
    if (!file) return;
    const form = new FormData();
    form.append("file", file);
    setBusy(true);
    setError(null);
    try {
      await apiUpload("/documents", form);
      formEl.reset();
      await load();
    } catch (err) {
      setError(String(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <h1>Documents</h1>
      {error && <p className="error">{error}</p>}
      <form className="card" onSubmit={upload}>
        <input type="file" name="file" accept=".pdf,.docx,.txt,.md" required />
        <button type="submit" disabled={busy}>{busy ? "Uploading..." : "Upload"}</button>
        <p className="muted">Numbered clauses (1., 2., ...) are extracted for review and quoting.</p>
      </form>
      <table>
        <thead><tr><th>Title</th><th>Versions</th><th>Clauses</th><th>Status</th></tr></thead>
        <tbody>
          {docs.map((d) => {
            const latest = d.versions[d.versions.length - 1];
            return (
              <tr key={d.id}>
                <td>{d.title}</td>
                <td>{d.versions.length}</td>
                <td>{latest.clauses.length}</td>
                <td>{latest.note}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
      {docs.length === 0 && !error && <p className="muted">No documents yet.</p>}
    </>
  );
}
