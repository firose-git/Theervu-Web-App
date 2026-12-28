"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Bell, CheckCheck } from "lucide-react";
import type { StoredNotification } from "@/lib/server/store";

export function NotificationsPanel({ initialItems }: { initialItems: StoredNotification[] }) {
  const router = useRouter();
  const [items, setItems] = useState(initialItems);
  const unread = items.filter((i) => !i.read).length;

  async function markOne(id: string) {
    const res = await fetch("/api/v1/notifications", {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ id }),
    });
    if (!res.ok) return;
    setItems((prev) => prev.map((n) => (n.id === id ? { ...n, read: true } : n)));
    router.refresh();
  }

  async function markAll() {
    const res = await fetch("/api/v1/notifications", {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ mark_all: true }),
    });
    if (!res.ok) return;
    setItems((prev) => prev.map((n) => ({ ...n, read: true })));
    router.refresh();
  }

  return (
    <div className="ud-page">
      <div className="workspace-intro">
        <div>
          <span className="eyebrow">NOTIFICATIONS</span>
          <h1 className="page-title">Activity &amp; updates</h1>
          <p className="muted">Genuine updates linked to your cases, documents, and account security.</p>
        </div>
        {unread > 0 && (
          <button type="button" className="button small secondary" onClick={markAll}>
            <CheckCheck size={15} />
            Mark all read ({unread})
          </button>
        )}
      </div>

      <section className="ud-card">
        {items.length === 0 ? (
          <div className="ud-empty-state">
            <p>No notifications yet. Events like creating a case, uploading documents, or changing your password will appear here.</p>
          </div>
        ) : (
          <div className="ud-notif-list">
            {items.map((item) => (
              <div key={item.id} className={`ud-notif-item ${item.read ? "read" : "unread"}`}>
                <span className="ud-notif-icon"><Bell size={16} /></span>
                <div className="ud-notif-body">
                  <strong>{item.title}</strong>
                  <p>{item.message}</p>
                  <small>{new Date(item.createdAt).toLocaleString()}</small>
                </div>
                <div className="ud-notif-actions">
                  {item.href && <Link href={item.href} className="text-link">Open</Link>}
                  {!item.read && (
                    <button type="button" className="ud-mini-btn" onClick={() => markOne(item.id)}>
                      Mark read
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
