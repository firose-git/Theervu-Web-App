"use client";

import { useState } from "react";
import { Plus } from "lucide-react";
import type { ReviewModerationItem } from "@/lib/server/store";

export function AdminContentManager({ initialReviews }: { initialReviews: ReviewModerationItem[] }) {
  const [reviews, setReviews] = useState(initialReviews);
  const [displayName, setDisplayName] = useState("");
  const [context, setContext] = useState("");
  const [quote, setQuote] = useState("");
  const [feedback, setFeedback] = useState<string | null>(null);

  async function addReview(event: React.FormEvent) {
    event.preventDefault();
    setFeedback(null);
    const res = await fetch("/api/admin/content", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ displayName, context, quote, rating: 5 }),
    });
    const data = await res.json();
    if (!res.ok) return setFeedback(data.error ?? "Unable to add review draft.");
    setReviews((prev) => [data.review, ...prev]);
    setDisplayName("");
    setContext("");
    setQuote("");
    setFeedback("Added pending review for moderation.");
  }

  async function moderate(id: string, status: ReviewModerationItem["status"]) {
    const res = await fetch("/api/admin/content", {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ id, status }),
    });
    if (!res.ok) return;
    const data = await res.json();
    setReviews((prev) => prev.map((r) => (r.id === id ? data.review : r)));
  }

  return (
    <>
      <form className="admin-card inline-create-form cols-3" onSubmit={addReview}>
        <input value={displayName} onChange={(e) => setDisplayName(e.target.value)} placeholder="Reviewer name" required />
        <input value={context} onChange={(e) => setContext(e.target.value)} placeholder="Issue context (e.g. Refund)" required />
        <input value={quote} onChange={(e) => setQuote(e.target.value)} placeholder="Verified user feedback text" required />
        <button type="submit" className="button small"><Plus size={14} /> Queue review</button>
      </form>
      {feedback && <div className="alert-banner info" role="status"><span>{feedback}</span></div>}
      <div className="admin-card section-gap">
        {reviews.length === 0 ? (
          <p className="muted">No pending reviews in the moderation queue yet. Reviews are only published after explicit approval.</p>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr><th>Name</th><th>Context</th><th>Feedback</th><th>Status</th></tr>
              </thead>
              <tbody>
                {reviews.map((item) => (
                  <tr key={item.id}>
                    <td><strong>{item.displayName}</strong></td>
                    <td>{item.context}</td>
                    <td>{item.quote}</td>
                    <td>
                      <select className="status-select" value={item.status} onChange={(e) => moderate(item.id, e.target.value as ReviewModerationItem["status"])}>
                        <option value="pending">Pending</option>
                        <option value="approved">Approved</option>
                        <option value="rejected">Rejected</option>
                      </select>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </>
  );
}
