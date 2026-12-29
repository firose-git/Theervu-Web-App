"use client";

import { useState } from "react";
import { PauseCircle, Plus } from "lucide-react";

export type AdminCategoryRow = {
  id: string;
  category_code: string;
  name_en: string;
  name_ta: string;
  jurisdiction_code: string;
  active: boolean;
};

export function AdminCategoriesManager({ initialItems }: { initialItems: AdminCategoryRow[] }) {
  const [items, setItems] = useState(initialItems);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [feedback, setFeedback] = useState<string | null>(null);

  async function addCategory(event: React.FormEvent) {
    event.preventDefault();
    setFeedback(null);
    const res = await fetch("/api/v1/admin/categories", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ name_en: name, description }),
    });
    const data = await res.json();
    if (!res.ok) {
      const msg =
        typeof data.error === "string"
          ? data.error
          : data.error?.message ?? "Unable to add category.";
      return setFeedback(msg);
    }
    const created: AdminCategoryRow = {
      id: data.category.id,
      category_code: data.category.category_code ?? "",
      name_en: data.category.name_en,
      name_ta: data.category.name_ta ?? data.category.name_en,
      jurisdiction_code: data.category.jurisdiction_code ?? "IN-TN",
      active: Boolean(data.category.active),
    };
    setItems((prev) => [created, ...prev]);
    setName("");
    setDescription("");
    setFeedback(`Added "${created.name_en}".`);
  }

  async function setActiveState(item: AdminCategoryRow, nextActive: boolean) {
    setFeedback(null);
    const res = await fetch("/api/v1/admin/categories", {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ id: item.id, active: nextActive }),
    });
    const data = await res.json();
    if (!res.ok) {
      const msg =
        typeof data.error === "string"
          ? data.error
          : data.error?.message ?? "Unable to update category.";
      return setFeedback(msg);
    }
    const updatedActive = data.category ? Boolean(data.category.active) : Boolean(data.active);
    setItems((prev) =>
      prev.map((c) => (c.id === item.id ? { ...c, active: updatedActive } : c))
    );
  }

  return (
    <>
      <form className="admin-card inline-create-form" onSubmit={addCategory}>
        <input value={name} onChange={(e) => setName(e.target.value)} placeholder="New category name" required />
        <input value={description} onChange={(e) => setDescription(e.target.value)} placeholder="Short description" required />
        <button type="submit" className="button small"><Plus size={14} /> Add</button>
      </form>
      {feedback && <div className="alert-banner info" role="status"><span>{feedback}</span></div>}
      <div className="admin-card section-gap">
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr><th>Category</th><th>Code</th><th>Jurisdiction</th><th>Status</th><th>Action</th></tr>
            </thead>
            <tbody>
              {items.map((item) => (
                <tr key={item.id}>
                  <td><strong>{item.name_en}</strong></td>
                  <td className="notranslate" translate="no"><code>{item.category_code}</code></td>
                  <td className="notranslate" translate="no">{item.jurisdiction_code}</td>
                  <td>
                    <button
                      type="button"
                      className={`status-badge toggle-badge ${item.active ? "resolved" : "needs_info"}`}
                      onClick={() => setActiveState(item, !item.active)}
                    >
                      {item.active ? "Active" : "Paused"}
                    </button>
                  </td>
                  <td>
                    <button
                      type="button"
                      className="icon-danger-btn"
                      onClick={() => setActiveState(item, false)}
                      disabled={!item.active}
                      aria-label={`Pause ${item.name_en}`}
                      title="Deactivate category (preserves audit history)"
                    >
                      <PauseCircle size={14} />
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
