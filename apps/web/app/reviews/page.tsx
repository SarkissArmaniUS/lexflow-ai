"use client";

import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";

type Review = { id: string; task: string; status: string; plan: string[] };

export default function ReviewsPage() {
  const [reviews, setReviews] = useState<Review[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<Review[]>("/reviews").then(setReviews).catch((e) => setError(String(e)));
  }, []);

  return (
    <>
      <h1>Agent reviews</h1>
      {error && <p className="error">{error}</p>}
      <p className="muted">Starting reviews will appear once agents are connected. A report stays non-final until a lawyer decides.</p>
      <table>
        <thead><tr><th>Task</th><th>Agent plan</th><th>Status</th></tr></thead>
        <tbody>
          {reviews.map((r) => (
            <tr key={r.id}><td>{r.task}</td><td>{r.plan.join(" → ")}</td><td>{r.status}</td></tr>
          ))}
        </tbody>
      </table>
    </>
  );
}
