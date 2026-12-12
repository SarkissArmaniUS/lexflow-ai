"use client";

import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";

type AuditEntry = { id: string; at: string; actor: string; action: string; route: string | null };

export default function AuditPage() {
  const [entries, setEntries] = useState<AuditEntry[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<AuditEntry[]>("/audit").then(setEntries).catch((e) => setError(String(e)));
  }, []);

  return (
    <>
      <h1>Audit log</h1>
      {error && <p className="error">{error}</p>}
      <table>
        <thead><tr><th>Time</th><th>Actor</th><th>Action</th><th>Route</th></tr></thead>
        <tbody>
          {entries.map((e) => (
            <tr key={e.id}><td>{e.at}</td><td>{e.actor}</td><td>{e.action}</td><td>{e.route ?? "—"}</td></tr>
          ))}
        </tbody>
      </table>
    </>
  );
}
