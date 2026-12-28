"use client";

import type { ReactNode } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  BookOpen,
  FileText,
  FolderKanban,
  LayoutDashboard,
  LogOut,
  Scale,
  ScrollText,
  Settings2,
  Tags,
  Users,
} from "lucide-react";
import { LanguageSwitcher } from "@/components/navigation/language-switcher";

const navGroups = [
  {
    label: "Workspace",
    items: [
      { href: "/admin", label: "Overview", icon: LayoutDashboard },
      { href: "/admin/cases", label: "Cases", icon: FolderKanban },
      { href: "/admin/users", label: "Users", icon: Users },
    ],
  },
  {
    label: "Knowledge & Rules",
    items: [
      { href: "/admin/categories", label: "Issue categories", icon: Tags },
      { href: "/admin/knowledge-sources", label: "Knowledge sources", icon: BookOpen },
      { href: "/admin/resolution-rules", label: "Resolution rules", icon: Scale },
    ],
  },
  {
    label: "Platform & Security",
    items: [
      { href: "/admin/content", label: "Content & reviews", icon: FileText },
      { href: "/admin/audit-logs", label: "Audit logs", icon: ScrollText },
      { href: "/admin/staff-permissions", label: "System settings", icon: Settings2 },
    ],
  },
];

export function AdminShell({
  children,
  adminEmail,
}: {
  children: ReactNode;
  adminEmail: string;
}) {
  const pathname = usePathname();
  const router = useRouter();

  async function handleLogout() {
    await fetch("/api/v1/admin/auth/logout", { method: "POST", credentials: "include" });
    router.push("/admin/login");
    router.refresh();
  }

  return (
    <div className="admin-layout">
      <aside className="admin-sidebar">
        <Link className="brand notranslate" translate="no" href="/admin">
          <span className="brand-mark">தீ</span>THEERVU
        </Link>
        <div className="admin-sidebar-label">ADMIN CONSOLE</div>

        <nav aria-label="Admin navigation" className="admin-nav-groups">
          {navGroups.map((group) => (
            <div key={group.label} className="admin-nav-group">
              <div className="admin-nav-group-label">{group.label}</div>
              {group.items.map((item) => {
                const active =
                  item.href === "/admin"
                    ? pathname === "/admin"
                    : pathname.startsWith(item.href);
                const Icon = item.icon;
                return (
                  <Link
                    href={item.href}
                    key={item.href}
                    className={active ? "active" : undefined}
                  >
                    <Icon size={16} aria-hidden="true" />
                    <span>{item.label}</span>
                  </Link>
                );
              })}
            </div>
          ))}
        </nav>

        <div className="admin-sidebar-footer">
          <div className="admin-email notranslate" translate="no" title={adminEmail}>
            {adminEmail}
          </div>
          <button
            type="button"
            className="admin-logout-btn"
            onClick={handleLogout}
          >
            <LogOut size={14} aria-hidden="true" />
            Sign out
          </button>
        </div>
      </aside>

      <main className="admin-content">
        <div className="admin-topbar">
          <div>
            <strong>Administration</strong>
            <span className="admin-topbar-sub">THEERVU Control Center</span>
          </div>
          <div className="admin-topbar-actions">
            <LanguageSwitcher variant="compact" />
            <Link className="button small secondary" href="/">
              View website
            </Link>
          </div>
        </div>
        {children}
      </main>
    </div>
  );
}
