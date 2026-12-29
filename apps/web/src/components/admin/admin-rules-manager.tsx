"use client";

import { useState } from "react";
import { Archive, Plus } from "lucide-react";

export type AdminResolutionRuleRow = {
  id: string;
  rule_key: string;
  category_code: string;
  version_number: number;
  status: string;
  definition?: {
    title?: string;
    route_name?: string;
    official_url?: string;
  };
};

const RULE_STATUSES = [
  "draft",
  "tested",
  "reviewed",
  "approved",
  "published",
  "retired",
] as const;

export function AdminRulesManager({ initialItems }: { initialItems: AdminResolutionRuleRow[] }) {
  const [items, setItems] = useState(initialItems);
  const [title, setTitle] = useState("");
  const [categoryCode, setCategoryCode] = useState("refund_replacement");
  const [routeName, setRouteName] = useState("National Consumer Helpline");
  const [feedback, setFeedback] = useState<string | null>(null);

  async function addRule(event: React.FormEvent) {
    event.preventDefault();
    setFeedback(null);
    const res = await fetch("/api/v1/admin/resolution-rules", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({
        title,
        category_code: categoryCode,
        version_number: 1,
        route_name: routeName,
      }),
    });
    const data = await res.json();
    if (!res.ok) {
      const msg =
        typeof data.error === "string"
          ? data.error
          : data.error?.message ?? "Unable to add rule.";
      return setFeedback(msg);
    }
    const raw = data.rule ?? data.resolution_rule;
    const created: AdminResolutionRuleRow = {
      id: raw.id ?? raw.rule_id,
      rule_key: raw.rule_key,
      category_code: categoryCode,
      version_number: raw.version_number ?? 1,
      status: raw.status,
      definition: { title, route_name: routeName },
    };
    setItems((prev) => [created, ...prev]);
    setTitle("");
    setFeedback(`Added "${created.rule_key}" (draft).`);
  }

  async function updateStatus(id: string, status: string) {
    setFeedback(null);
    const res = await fetch("/api/v1/admin/resolution-rules", {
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
          : data.error?.message ?? "Unable to update rule status.";
      return setFeedback(msg);
    }
    const nextStatus = data.status ?? data.resolution_rule?.status ?? status;
    setItems((prev) => prev.map((r) => (r.id === id ? { ...r, status: nextStatus } : r)));
  }

  return (
    <>
      <form className="admin-card inline-create-form cols-3" onSubmit={addRule}>
        <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Rule title" required />
        <input value={categoryCode} onChange={(e) => setCategoryCode(e.target.value)} placeholder="Category code" required />
        <input value={routeName} onChange={(e) => setRouteName(e.target.value)} placeholder="Official route name" required />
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
                  <td><strong>{item.definition?.title ?? item.rule_key}</strong></td>
                  <td className="notranslate" translate="no"><code>{item.category_code}</code></td>
                  <td className="notranslate" translate="no"><code>v{item.version_number}</code></td>
                  <td>
                    <select className="status-select" value={item.status} onChange={(e) => updateStatus(item.id, e.target.value)}>
                      {!RULE_STATUSES.includes(item.status as (typeof RULE_STATUSES)[number]) && (
                        <option value={item.status}>{item.status}</option>
                      )}
                      {RULE_STATUSES.map((st) => (
                        <option key={st} value={st}>{st}</option>
                      ))}
                    </select>
                  </td>
                  <td>
                    <button
                      type="button"
                      className="icon-danger-btn"
                      onClick={() => updateStatus(item.id, "retired")}
                      disabled={item.status === "retired"}
                      aria-label={`Retire ${item.rule_key}`}
                      title="Retire rule (preserves execution history)"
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
