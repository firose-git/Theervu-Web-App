"use client";

import { useState } from "react";
import { parseJsonResponse } from "@/lib/api/safe-json";
import type { CaseStatus } from "@/lib/server/store";

type AdminCaseRow = {
  id: string;
  title: string;
  category: string;
  userEmail: string;
  status: CaseStatus;
  createdAt: string;
};

const OPTIONS: { value: CaseStatus; label: string }[] = [
  { value: "draft", label: "Draft" },
  { value: "submitted", label: "In Progress (Submitted)" },
  { value: "in_review", label: "In review" },
  { value: "needs_info", label: "Awaiting info" },
  { value: "guidance_ready", label: "Guidance ready" },
  { value: "prepared", label: "Prepared" },
  { value: "resolved", label: "Resolved" },
  { value: "closed", label: "Closed" },
];

export function AdminCasesTable({ initialCases }: { initialCases: AdminCaseRow[] }) {
  const [cases, setCases] = useState(initialCases);
  const [updatingId, setUpdatingId] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  async function updateStatus(caseId: string, status: CaseStatus) {
    setUpdatingId(caseId);
    setFeedback(null);
    try {
      const res = await fetch("/api/v1/admin/cases", {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ case_id: caseId, status }),
      });
      const { data } = await parseJsonResponse<{ error?: string }>(res);
      if (!res.ok) {
        setFeedback(data.error ?? `Unable to update status (HTTP ${res.status}).`);
        return;
      }
      setCases((current) =>
        current.map((item) => (item.id === caseId ? { ...item, status } : item))
      );
      setFeedback(`Updated ${caseId} to ${status.replace("_", " ")}.`);
    } catch {
      setFeedback("Network error while updating case status.");
    } finally {
      setUpdatingId(null);
    }
  }

  if (cases.length === 0) {
    return <p className="muted">No cases submitted yet.</p>;
  }

  return (
    <>
      {feedback && (
        <div className="alert-banner info" role="status">
          <span>{feedback}</span>
        </div>
      )}
      <div className="table-wrap">
        <table className="data-table">
          <thead>
            <tr>
              <th>Reference</th>
              <th>Title</th>
              <th>Category</th>
              <th>User</th>
              <th>Status</th>
              <th>Created</th>
            </tr>
          </thead>
          <tbody>
            {cases.map((item) => (
              <tr key={item.id}>
                <td>{item.id}</td>
                <td>{item.title}</td>
                <td>{item.category}</td>
                <td>{item.userEmail}</td>
                <td>
                  <select
                    className="status-select"
                    value={item.status}
                    disabled={updatingId === item.id}
                    aria-label={`Status for ${item.id}`}
                    onChange={(event) =>
                      updateStatus(item.id, event.target.value as CaseStatus)
                    }
                  >
                    {OPTIONS.map((opt) => (
                      <option key={opt.value} value={opt.value}>
                        {opt.label}
                      </option>
                    ))}
                  </select>
                </td>
                <td>{new Date(item.createdAt).toLocaleDateString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
