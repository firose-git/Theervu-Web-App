"use client";

import { useState, type ReactNode } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  Bell,
  BookOpen,
  ChevronDown,
  FileText,
  FolderOpen,
  Headphones,
  HelpCircle,
  Home,
  LogOut,
  Menu,
  PanelLeftClose,
  PanelLeftOpen,
  PlusCircle,
  User,
  X,
} from "lucide-react";
import { AssistantLauncher } from "@/components/chatbot/assistant-launcher";
import { LanguageSwitcher } from "@/components/navigation/language-switcher";

function getInitials(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return "U";
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
}

export function openTheervuAssistant() {
  window.dispatchEvent(new Event("theervu:open-assistant"));
}

const TOP_NAV = [
  { href: "/app", label: "Home", icon: Home, exact: true },
  { href: "/app/cases", label: "My Cases", icon: FolderOpen, exact: false },
  { href: "/app/documents", label: "Documents", icon: FileText, exact: false },
  { href: "/app/guides", label: "Guides", icon: BookOpen, exact: false },
  { href: "/app/help", label: "Help", icon: HelpCircle, exact: false },
];

export function UserWorkspaceShell({
  children,
  userName,
  userEmail,
  unreadCount,
}: {
  children: ReactNode;
  userName: string;
  userEmail: string;
  unreadCount: number;
}) {
  const pathname = usePathname();
  const router = useRouter();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);

  const initials = getInitials(userName);

  async function handleLogout() {
    await fetch("/api/v1/auth/logout", { method: "POST", credentials: "include" });
    router.push("/login");
    router.refresh();
  }

  function isActive(href: string, exact = false) {
    if (exact) return pathname === href;
    return pathname.startsWith(href);
  }

  const sidebarItems = [
    { href: "/app", label: "Dashboard", icon: Home, exact: true },
    { href: "/app/problem/start", label: "Start a New Case", icon: PlusCircle, exact: false },
    { href: "/app/cases", label: "My Cases", icon: FolderOpen, exact: false },
    { href: "/app/documents", label: "Documents", icon: FileText, exact: false },
    { href: "/app/guides", label: "Guides & Resources", icon: BookOpen, exact: false },
    { href: "/app/notifications", label: "Notifications", icon: Bell, exact: false, badge: unreadCount },
    { href: "/app/account", label: "My Account", icon: User, exact: false },
    { href: "/app/help", label: "Help & Support", icon: HelpCircle, exact: false },
  ];

  return (
    <div className="ud-shell">
      {/* Top Authenticated Header */}
      <header className="ud-header">
        <div className="ud-header-left">
          <button
            type="button"
            className="ud-icon-btn ud-mobile-toggle"
            onClick={() => setMobileOpen((v) => !v)}
            aria-label="Toggle navigation menu"
          >
            {mobileOpen ? <X size={19} /> : <Menu size={19} />}
          </button>

          <Link className="ud-brand notranslate" translate="no" href="/app">
            <span className="ud-brand-mark">தீ</span>
            <span className="ud-brand-copy">
              <strong>THEERVU (தீர்வு)</strong>
              <small>Every problem deserves a solution.</small>
            </span>
          </Link>
        </div>

        <nav className="ud-top-nav" aria-label="Primary workspace navigation">
          {TOP_NAV.map((item) => {
            const Icon = item.icon;
            const active = isActive(item.href, item.exact);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={active ? "active" : undefined}
              >
                <Icon size={15} aria-hidden="true" />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>

        <div className="ud-header-right">
          <LanguageSwitcher variant="compact" />

          <Link
            href="/app/notifications"
            className="ud-icon-btn ud-bell"
            aria-label={`Notifications (${unreadCount} unread)`}
          >
            <Bell size={18} />
            {unreadCount > 0 && (
              <span className="ud-badge-dot">{unreadCount > 9 ? "9+" : unreadCount}</span>
            )}
          </Link>

          <div className="ud-profile-wrap">
            <button
              type="button"
              className="ud-avatar-btn notranslate"
              translate="no"
              onClick={() => setProfileOpen((v) => !v)}
              aria-expanded={profileOpen}
              aria-label="User account menu"
            >
              <span className="ud-avatar">{initials}</span>
              <ChevronDown size={14} aria-hidden="true" />
            </button>

            {profileOpen && (
              <div className="ud-profile-menu" role="menu">
                <div className="ud-profile-meta">
                  <strong className="notranslate" translate="no">{userName}</strong>
                  <small className="notranslate" translate="no">{userEmail}</small>
                </div>
                <Link href="/app/account" onClick={() => setProfileOpen(false)}>
                  <User size={14} /> My Account
                </Link>
                <button type="button" onClick={handleLogout}>
                  <LogOut size={14} /> Logout
                </button>
              </div>
            )}
          </div>
        </div>
      </header>

      <div className={`ud-body ${collapsed ? "collapsed" : ""}`}>
        {/* Mobile Backdrop */}
        {mobileOpen && (
          <div
            className="ud-backdrop"
            onClick={() => setMobileOpen(false)}
            aria-hidden="true"
          />
        )}

        {/* Deep Teal Sidebar */}
        <aside className={`ud-sidebar ${mobileOpen ? "mobile-open" : ""}`}>
          <div className="ud-sidebar-top">
            <button
              type="button"
              className="ud-collapse-btn"
              onClick={() => setCollapsed((v) => !v)}
              aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
              title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            >
              {collapsed ? <PanelLeftOpen size={16} /> : <PanelLeftClose size={16} />}
            </button>
          </div>

          <nav className="ud-side-nav" aria-label="Dashboard sidebar">
            {sidebarItems.map((item) => {
              const Icon = item.icon;
              const active = isActive(item.href, item.exact);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={active ? "active" : undefined}
                  onClick={() => setMobileOpen(false)}
                  title={collapsed ? item.label : undefined}
                >
                  <Icon size={18} aria-hidden="true" />
                  <span className="ud-nav-label">{item.label}</span>
                  {item.badge && item.badge > 0 ? (
                    <span className="ud-side-badge">{item.badge > 99 ? "99+" : item.badge}</span>
                  ) : null}
                </Link>
              );
            })}

            <button
              type="button"
              className="ud-side-logout"
              onClick={handleLogout}
              title={collapsed ? "Logout" : undefined}
            >
              <LogOut size={18} aria-hidden="true" />
              <span className="ud-nav-label">Logout</span>
            </button>
          </nav>

          {!collapsed && (
            <div className="ud-sidebar-help">
              <div className="ud-help-icon">
                <Headphones size={20} aria-hidden="true" />
              </div>
              <div>
                <strong>Need Help?</strong>
                <p>Get guidance from THEERVU Assistant</p>
              </div>
              <button
                type="button"
                className="ud-chat-cta"
                onClick={() => {
                  setMobileOpen(false);
                  openTheervuAssistant();
                }}
              >
                Chat Now →
              </button>
            </div>
          )}
        </aside>

        {/* Main Content Area */}
        <main className="ud-main">{children}</main>
      </div>

      <AssistantLauncher />
    </div>
  );
}
