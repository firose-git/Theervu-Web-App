"use client";

import { useState } from "react";

export type AdminReviewRow = {
  id: string;
  display_name: string;
  context: string;
  quote: string;
  rating: number;
  status: "pending" | "approved" | "rejected";
  created_at?: string;
};

export function AdminContentManager({ initialReviews }: { initialReviews: AdminReviewRow[] }) {
  const [reviews, setReviews] = useState(initialReviews);
  const [feedback, setFeedback] = useState<string | null>(null);

  async function moderate(id: string, status: AdminReviewRow["status"]) {
    setFeedback(null);
    const res = await fetch("/api/v1/admin/content", {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ id, status }),
    });
    const data = await res.json();
    if (!res.ok) {
      const msg =
        typeof data.error === "string"
          ? data.error
          : data.error?.message ?? "Unable to update moderation status.";
      return setFeedback(msg);
    }
    setReviews((prev) =>
      prev.map((r) => (r.id === id ? { ...r, status: data.review?.status ?? status } : r))
    );
    setFeedback(`Updated review status to ${status}.`);
  }

  return (
    <>
      {feedback && <div className="alert-banner info" role="status"><span>{feedback}</span></div>}
      <div className="admin-card section-gap">
        {reviews.length === 0 ? (
          <p className="muted">
            No user-submitted reviews in the moderation queue yet. Reviews submitted through case feedback appear here for explicit approval.
          </p>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr><th>Name</th><th>Context</th><th>Feedback</th><th>Status</th></tr>
              </thead>
              <tbody>
                {reviews.map((item) => (
                  <tr key={item.id}>
                    <td><strong>{item.display_name}</strong></td>
                    <td>{item.context}</td>
                    <td>{item.quote}</td>
                    <td>
                      <select
                        className="status-select"
                        value={item.status}
                        onChange={(e) => moderate(item.id, e.target.value as AdminReviewRow["status"])}
                      >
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
