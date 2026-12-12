"use client";

import { FormEvent, useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";

type ClientRequest = { id: string; client_name: string; request_type: string; status: string; consent: { given_at: string } };

export default function RequestsPage() {
  const [items, setItems] = useState<ClientRequest[]>([]);
  const [error, setError] = useState<string | null>(null);

  const load = () => apiFetch<ClientRequest[]>("/requests").then(setItems).catch((e) => setError(String(e)));
  useEffect(() => { load(); }, []);

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const formEl = e.currentTarget; // keep the reference: currentTarget is null after await
    const f = new FormData(formEl);
    setError(null);
    try {
      await apiFetch("/requests", {
        method: "POST",
        body: JSON.stringify({
          client_name: f.get("client_name"),
          contact: f.get("contact"),
          request_type: f.get("request_type"),
          description: f.get("description"),
          consent_to_processing: f.get("consent") === "on",
        }),
      });
      formEl.reset();
      load();
    } catch (err) {
      setError(String(err));
    }
  }

  return (
    <>
      <h1>Client requests</h1>
      {error && <p className="error">{error}</p>}
      <form className="card" onSubmit={submit}>
        <input name="client_name" placeholder="Client name" required />
        <input name="contact" placeholder="Contact" required />
        <input name="request_type" placeholder="Request type" required />
        <textarea name="description" placeholder="Description" required />
        <label><input type="checkbox" name="consent" style={{ width: "auto" }} /> I consent to the processing of personal data</label>
        <button type="submit">Submit</button>
      </form>
      <table>
        <thead><tr><th>Client</th><th>Type</th><th>Status</th><th>Consent</th></tr></thead>
        <tbody>
          {items.map((r) => (
            <tr key={r.id}><td>{r.client_name}</td><td>{r.request_type}</td><td>{r.status}</td><td>{r.consent.given_at}</td></tr>
          ))}
        </tbody>
      </table>
    </>
  );
}
