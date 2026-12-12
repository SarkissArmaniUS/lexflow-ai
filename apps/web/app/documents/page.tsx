"use client";

import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";

type Doc = { id: string; title: string; versions: { version: number; note: string }[] };

export default function DocumentsPage() {
  const [docs, setDocs] = useState<Doc[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<Doc[]>("/documents").then(setDocs).catch((e) => setError(String(e)));
  }, []);

  return (
    <>
      <h1>Documents</h1>
      {error && <p className="error">{error}</p>}
      <table>
        <thead><tr><th>Title</th><th>Versions</th><th>Status</th></tr></thead>
        <tbody>
          {docs.map((d) => (
            <tr key={d.id}>
              <td>{d.title}</td>
              <td>{d.versions.length}</td>
              <td>{d.versions[d.versions.length - 1].note}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {docs.length === 0 && !error && <p className="muted">No documents yet.</p>}
    </>
  );
}
