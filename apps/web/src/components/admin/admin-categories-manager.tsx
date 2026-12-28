"use client";

import { useState } from "react";
import { Plus, Trash2 } from "lucide-react";
import type { CategoryItem } from "@/lib/server/store";

export function AdminCategoriesManager({ initialItems }: { initialItems: CategoryItem[] }) {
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
    if (!res.ok) return setFeedback(data.error ?? "Unable to add category.");
    setItems((prev) => [data.category, ...prev]);
    setName("");
    setDescription("");
    setFeedback(`Added "${data.category.name}".`);
  }

  async function toggleActive(item: CategoryItem) {
    const res = await fetch("/api/v1/admin/categories", {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ id: item.id, active: !item.active }),
    });
    if (!res.ok) return;
    const data = await res.json();
    setItems((prev) => prev.map((c) => (c.id === item.id ? data.category : c)));
  }

  async function remove(id: string) {
    const res = await fetch(`/api/admin/categories?id=${encodeURIComponent(id)}`, { method: "DELETE" });
    if (!res.ok) return;
    setItems((prev) => prev.filter((c) => c.id !== id));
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
              <tr><th>Category</th><th>Description</th><th>Status</th><th>Action</th></tr>
            </thead>
            <tbody>
              {items.map((item) => (
                <tr key={item.id}>
                  <td><strong>{item.name}</strong></td>
                  <td>{item.description}</td>
                  <td>
                    <button type="button" className={`status-badge toggle-badge ${item.active ? "resolved" : "needs_info"}`} onClick={() => toggleActive(item)}>
                      {item.active ? "Active" : "Paused"}
                    </button>
                  </td>
                  <td>
                    <button type="button" className="icon-danger-btn" onClick={() => remove(item.id)} aria-label={`Delete ${item.name}`}>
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
