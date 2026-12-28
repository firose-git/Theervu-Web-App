"use client";

import { useState } from "react";
import { Plus, Trash2 } from "lucide-react";
import type { KnowledgeSourceItem } from "@/lib/server/store";

export function AdminSourcesManager({ initialItems }: { initialItems: KnowledgeSourceItem[] }) {
  const [items, setItems] = useState(initialItems);
  const [title, setTitle] = useState("");
  const [jurisdiction, setJurisdiction] = useState("Tamil Nadu, India");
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
        jurisdiction_code: jurisdiction,
        official_url: sourceUrl,
      }),
    });
    const data = await res.json();
    if (!res.ok) return setFeedback(data.error ?? "Unable to add source.");
    setItems((prev) => [data.knowledgeSource, ...prev]);
    setTitle("");
    setSourceUrl("");
    setFeedback(`Added "${data.knowledgeSource.title}".`);
  }

  async function updateStatus(id: string, status: KnowledgeSourceItem["status"]) {
    const res = await fetch("/api/v1/admin/knowledge-sources", {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ id, status }),
    });
    if (!res.ok) return;
    const data = await res.json();
    setItems((prev) => prev.map((s) => (s.id === id ? data.knowledgeSource : s)));
  }

  async function remove(id: string) {
    const res = await fetch(`/api/admin/knowledge-sources?id=${encodeURIComponent(id)}`, { method: "DELETE" });
    if (!res.ok) return;
    setItems((prev) => prev.filter((s) => s.id !== id));
  }

  return (
    <>
      <form className="admin-card inline-create-form cols-3" onSubmit={addSource}>
        <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Source title" required />
        <input value={jurisdiction} onChange={(e) => setJurisdiction(e.target.value)} placeholder="Jurisdiction" required />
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
                  <td>{item.jurisdiction}</td>
                  <td><a className="text-link notranslate" translate="no" href={item.sourceUrl} target="_blank" rel="noreferrer">Open</a></td>
                  <td>
                    <select className="status-select" value={item.status} onChange={(e) => updateStatus(item.id, e.target.value as KnowledgeSourceItem["status"])}>
                      <option value="verified">Verified</option>
                      <option value="pending_review">Pending review</option>
                      <option value="draft">Draft</option>
                    </select>
                  </td>
                  <td>
                    <button type="button" className="icon-danger-btn" onClick={() => remove(item.id)} aria-label={`Delete ${item.title}`}>
                      <Trash2 size={14} />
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
