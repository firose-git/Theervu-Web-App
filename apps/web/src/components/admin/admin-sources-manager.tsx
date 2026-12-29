"use client";

import { useState } from "react";
import { Archive, Plus } from "lucide-react";

export type AdminKnowledgeSourceRow = {
  id: string;
  title: string;
  publisher?: string;
  official_url: string;
  jurisdiction_code: string;
  version_label?: string;
  status: string;
  last_checked_at?: string | null;
  review_by_date?: string | null;
};

const SOURCE_STATUSES = [
  "draft",
  "submitted",
  "reviewed",
  "approved",
  "published",
  "expired",
  "withdrawn",
] as const;

export function AdminSourcesManager({ initialItems }: { initialItems: AdminKnowledgeSourceRow[] }) {
  const [items, setItems] = useState(initialItems);
  const [title, setTitle] = useState("");
  const [jurisdiction, setJurisdiction] = useState("IN-TN");
  const [sourceUrl, setSourceUrl] = useState("");
  const [feedback, setFeedback] = useState<string | null>(null);

  async function addSource(event: React.FormEvent) {
    event.preventDefault();
    setFeedback(null);
    const res = await fetch("/api/v1/admin/knowledge-sources", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({
        title,
        jurisdiction_code: jurisdiction.trim() || "IN-TN",
        official_url: sourceUrl,
      }),
    });
    const data = await res.json();
    if (!res.ok) {
      const msg =
        typeof data.error === "string"
          ? data.error
          : data.error?.message ?? "Unable to add source.";
      return setFeedback(msg);
    }
    const raw = data.source ?? data.knowledge_source;
    const created: AdminKnowledgeSourceRow = {
      id: raw.id ?? raw.source_id,
      title: raw.title,
      publisher: raw.publisher,
      official_url: raw.official_url,
      jurisdiction_code: raw.jurisdiction_code ?? (jurisdiction.trim() || "IN-TN"),
      version_label: raw.version_label ?? "v1.0",
      status: raw.status,
    };
    setItems((prev) => [created, ...prev]);
    setTitle("");
    setSourceUrl("");
    setFeedback(`Added "${created.title}" (status: ${created.status}).`);
  }

  async function updateStatus(id: string, status: string) {
    setFeedback(null);
    const res = await fetch("/api/v1/admin/knowledge-sources", {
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
          : data.error?.message ?? "Unable to update source status.";
      return setFeedback(msg);
    }
    const nextStatus = data.status ?? data.knowledge_source?.status ?? status;
    setItems((prev) => prev.map((s) => (s.id === id ? { ...s, status: nextStatus } : s)));
  }

  return (
    <>
      <form className="admin-card inline-create-form cols-3" onSubmit={addSource}>
        <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Source title" required />
        <input value={jurisdiction} onChange={(e) => setJurisdiction(e.target.value)} placeholder="IN-TN" required />
        <input value={sourceUrl} onChange={(e) => setSourceUrl(e.target.value)} type="url" placeholder="https://official-source.gov.in" required />
        <button type="submit" className="button small"><Plus size={14} /> Add</button>
      </form>
      {feedback && <div className="alert-banner info" role="status"><span>{feedback}</span></div>}
      <div className="admin-card section-gap">
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr><th>Source</th><th>Jurisdiction</th><th>URL</th><th>Status</th><th>Action</th></tr>
            </thead>
            <tbody>
              {items.map((item) => (
                <tr key={item.id}>
                  <td><strong>{item.title}</strong></td>
                  <td className="notranslate" translate="no">{item.jurisdiction_code}</td>
                  <td><a className="text-link notranslate" translate="no" href={item.official_url} target="_blank" rel="noreferrer">Open</a></td>
                  <td>
                    <select className="status-select" value={item.status} onChange={(e) => updateStatus(item.id, e.target.value)}>
                      {!SOURCE_STATUSES.includes(item.status as (typeof SOURCE_STATUSES)[number]) && (
                        <option value={item.status}>{item.status}</option>
                      )}
                      {SOURCE_STATUSES.map((st) => (
                        <option key={st} value={st}>{st}</option>
                      ))}
                    </select>
                  </td>
                  <td>
                    <button
                      type="button"
                      className="icon-danger-btn"
                      onClick={() => updateStatus(item.id, "withdrawn")}
                      disabled={item.status === "withdrawn"}
                      aria-label={`Withdraw ${item.title}`}
                      title="Withdraw source (preserves audit provenance)"
                    >
                      <Archive size={14} />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </>
  );
}
