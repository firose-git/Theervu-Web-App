"use client";

import { useState } from "react";
import { Plus, Trash2 } from "lucide-react";
import type { ResolutionRuleItem } from "@/lib/server/store";

export function AdminRulesManager({ initialItems }: { initialItems: ResolutionRuleItem[] }) {
  const [items, setItems] = useState(initialItems);
  const [title, setTitle] = useState("");
  const [category, setCategory] = useState("Refund or replacement");
  const [version, setVersion] = useState("v1.0");
  const [feedback, setFeedback] = useState<string | null>(null);

  async function addRule(event: React.FormEvent) {
    event.preventDefault();
    setFeedback(null);
    const res = await fetch("/api/admin/resolution-rules", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title, category, version, status: "draft" }),
    });
    const data = await res.json();
    if (!res.ok) return setFeedback(data.error ?? "Unable to add rule.");
    setItems((prev) => [data.resolutionRule, ...prev]);
    setTitle("");
    setFeedback(`Added "${data.resolutionRule.title}".`);
  }

  async function updateStatus(id: string, status: ResolutionRuleItem["status"]) {
    const res = await fetch("/api/admin/resolution-rules", {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ id, status }),
    });
    if (!res.ok) return;
    const data = await res.json();
    setItems((prev) => prev.map((r) => (r.id === id ? data.resolutionRule : r)));
  }

  async function remove(id: string) {
    const res = await fetch(`/api/admin/resolution-rules?id=${encodeURIComponent(id)}`, { method: "DELETE" });
    if (!res.ok) return;
    setItems((prev) => prev.filter((r) => r.id !== id));
  }

  return (
    <>
      <form className="admin-card inline-create-form cols-3" onSubmit={addRule}>
        <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Rule title" required />
        <input value={category} onChange={(e) => setCategory(e.target.value)} placeholder="Category" required />
        <input value={version} onChange={(e) => setVersion(e.target.value)} placeholder="Version" required />
        <button type="submit" className="button small"><Plus size={14} /> Add</button>
      </form>
      {feedback && <div className="alert-banner info" role="status"><span>{feedback}</span></div>}
      <div className="admin-card section-gap">
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr><th>Rule</th><th>Category</th><th>Version</th><th>Status</th><th>Action</th></tr>
            </thead>
            <tbody>
              {items.map((item) => (
                <tr key={item.id}>
                  <td><strong>{item.title}</strong></td>
                  <td>{item.category}</td>
                  <td className="notranslate" translate="no"><code>{item.version}</code></td>
                  <td>
                    <select className="status-select" value={item.status} onChange={(e) => updateStatus(item.id, e.target.value as ResolutionRuleItem["status"])}>
                      <option value="active">Active</option>
                      <option value="review">In review</option>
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
