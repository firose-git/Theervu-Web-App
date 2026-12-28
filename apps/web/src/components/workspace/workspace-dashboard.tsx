"use client";

import Link from "next/link";
import {
  Binoculars,
  CheckCircle2,
  ChevronRight,
  ClipboardCheck,
  FileText,
  FolderOpen,
  FolderPlus,
  HelpCircle,
  Hourglass,
  LayoutGrid,
  Lightbulb,
  MessageSquare,
  PencilLine,
  Plus,
  Send,
  UploadCloud,
} from "lucide-react";
import { openTheervuAssistant } from "@/components/layout/user-workspace-shell";

type CaseItem = {
  id: string;
  title: string;
  category: string;
  status: string;
  updatedAt: string;
};

const STATUS_META: Record<string, { label: string; className: string }> = {
  draft: { label: "Draft", className: "draft" },
  submitted: { label: "In Progress", className: "progress" },
  in_review: { label: "In Progress", className: "progress" },
  needs_info: { label: "Awaiting Info", className: "awaiting" },
  guidance_ready: { label: "Guidance Ready", className: "guidance" },
  prepared: { label: "Prepared", className: "prepared" },
  resolved: { label: "Resolved", className: "resolved" },
  closed: { label: "Closed", className: "closed" },
};

const JOURNEY_STEPS = [
  { label: "Choose Issue Category", icon: LayoutGrid },
  { label: "Describe Your Problem", icon: PencilLine },
  { label: "Upload Documents", icon: UploadCloud },
  { label: "Get Process & Checklist", icon: ClipboardCheck },
  { label: "Prepare Complaint / Request", icon: FileText },
  { label: "Save & Track Progress", icon: Send },
];

const QUICK_HELP = [
  { href: "/app/guides#authority", label: "Which authority to contact?", icon: FileText },
  { href: "/app/guides#checklist", label: "Required documents checklist", icon: ClipboardCheck },
  { href: "/app/guides#templates", label: "Complaint letter templates", icon: FileText },
  { href: "/app/help", label: "Frequently asked questions (FAQ)", icon: HelpCircle },
];

export function WorkspaceDashboard({
  user,
  cases,
}: {
  user: { fullName: string; email: string };
  cases: CaseItem[];
}) {
  const firstName = user.fullName.trim().split(/\s+/)[0] || user.fullName;

  const totalCount = cases.length;
  const draftCount = cases.filter((c) => c.status === "draft").length;
  const resolvedCount = cases.filter(
    (c) => c.status === "resolved" || c.status === "closed"
  ).length;
  const inProgressCount = totalCount - draftCount - resolvedCount;

  return (
    <div className="ud-page">
      {/* Welcome Banner matching uploaded mockup */}
      <section className="ud-welcome">
        <div className="ud-welcome-copy">
          <h1>
            Welcome back, <span className="notranslate" translate="no">{firstName}</span>!
          </h1>
          <p>
            Raise a problem, understand the right process, prepare your documents and track everything in one place.
          </p>
        </div>
        <div className="ud-welcome-art" aria-hidden="true">
          <svg viewBox="0 0 280 120" fill="none" className="ud-civic-svg">
            <ellipse cx="145" cy="112" rx="125" ry="12" fill="#cde8df" opacity="0.65" />
            <path d="M55 110 C95 72, 165 65, 270 98 L270 115 L55 115 Z" fill="#b7e1d1" opacity="0.55" />
            {/* Checklist Card */}
            <rect x="34" y="20" width="76" height="86" rx="10" fill="#ffffff" stroke="#c8e3da" strokeWidth="2" />
            <circle cx="52" cy="41" r="7" fill="#0f766e" />
            <path d="M49 41l2 2 4-4" stroke="#ffffff" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
            <rect x="65" y="38" width="32" height="5" rx="2.5" fill="#d9ece5" />
            <circle cx="52" cy="61" r="7" fill="#0f766e" />
            <path d="M49 61l2 2 4-4" stroke="#ffffff" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
            <rect x="65" y="58" width="28" height="5" rx="2.5" fill="#d9ece5" />
            <circle cx="52" cy="81" r="7" fill="#149689" />
            <path d="M49 81l2 2 4-4" stroke="#ffffff" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
            <rect x="65" y="78" width="34" height="5" rx="2.5" fill="#d9ece5" />
            {/* Folder */}
            <path d="M104 68 h24 l6 7 h36 v31 h-66 z" fill="#f3c667" opacity="0.92" />
            <rect x="108" y="64" width="52" height="18" rx="4" fill="#d8e9e4" />
            {/* Civic Building */}
            <polygon points="154,48 205,24 256,48" fill="#0d4f52" />
            <rect x="159" y="48" width="92" height="6" fill="#146364" />
            <rect x="166" y="54" width="10" height="44" fill="#d7e8e6" />
            <rect x="184" y="54" width="10" height="44" fill="#d7e8e6" />
            <rect x="202" y="54" width="10" height="44" fill="#d7e8e6" />
            <rect x="220" y="54" width="10" height="44" fill="#d7e8e6" />
            <rect x="238" y="54" width="10" height="44" fill="#d7e8e6" />
            <rect x="152" y="96" width="106" height="9" rx="2" fill="#2c6f70" />
          </svg>
        </div>
      </section>

      {/* 4 Pastel Summary KPI Cards */}
      <section className="ud-kpi-grid" aria-label="Case summary">
        <div className="ud-kpi blue">
          <span className="ud-kpi-icon"><FolderOpen size={20} /></span>
          <div>
            <span className="ud-kpi-label">My Cases</span>
            <strong>{totalCount}</strong>
            <small>All your cases</small>
          </div>
        </div>

        <div className="ud-kpi amber">
          <span className="ud-kpi-icon"><Hourglass size={20} /></span>
          <div>
            <span className="ud-kpi-label">In Progress</span>
            <strong>{inProgressCount}</strong>
            <small>Being processed</small>
          </div>
        </div>

        <div className="ud-kpi green">
          <span className="ud-kpi-icon"><CheckCircle2 size={20} /></span>
          <div>
            <span className="ud-kpi-label">Resolved</span>
            <strong>{resolvedCount}</strong>
            <small>Marked as resolved</small>
          </div>
        </div>

        <div className="ud-kpi lavender">
          <span className="ud-kpi-icon"><FileText size={20} /></span>
          <div>
            <span className="ud-kpi-label">Drafts</span>
            <strong>{draftCount}</strong>
            <small>Not yet submitted</small>
          </div>
        </div>
      </section>

      {/* Main Two-Column Content Grid */}
      <div className="ud-grid">
        <div className="ud-col-main">
          {/* Start a New Case Card */}
          <section className="ud-card ud-start-card">
            <div className="ud-card-head">
              <div className="ud-start-title">
                <span className="ud-start-icon"><FolderPlus size={20} /></span>
                <div>
                  <h2>Start a New Case</h2>
                  <p>Follow a simple step-by-step process to get the right resolution.</p>
                </div>
              </div>
              <Link href="/app/problem/start" className="button small">
                <Plus size={15} aria-hidden="true" />
                <span>Start New Case</span>
              </Link>
            </div>

            <div className="ud-journey-row">
              {JOURNEY_STEPS.map((step, idx) => {
                const Icon = step.icon;
                return (
                  <div className="ud-journey-item" key={step.label}>
                    <div className="ud-journey-step">
                      <span className="ud-journey-circle">
                        <Icon size={20} aria-hidden="true" />
                      </span>
                      <span className="ud-journey-label">{step.label}</span>
                    </div>
                    {idx < JOURNEY_STEPS.length - 1 && (
                      <ChevronRight size={15} className="ud-journey-arrow" aria-hidden="true" />
                    )}
                  </div>
                );
              })}
            </div>
          </section>

          {/* Recent Cases Card */}
          <section className="ud-card">
            <div className="ud-card-head">
              <h2>Recent Cases</h2>
              <Link href="/app/cases" className="text-link">
                View All Cases →
              </Link>
            </div>

            {cases.length === 0 ? (
              <div className="ud-empty-state">
                <p>No cases saved yet. Start your first case to organise facts, documents, and next steps.</p>
                <Link href="/app/problem/start" className="button small">
                  <Plus size={15} />
                  <span>Start a New Case</span>
                </Link>
              </div>
            ) : (
              <div className="table-wrap">
                <table className="ud-table">
                  <thead>
                    <tr>
                      <th>Case Title</th>
                      <th>Category</th>
                      <th>Status</th>
                      <th>Last Updated</th>
                      <th aria-label="Open case" />
                    </tr>
                  </thead>
                  <tbody>
                    {cases.slice(0, 5).map((item) => {
                      const status = STATUS_META[item.status] ?? {
                        label: item.status,
                        className: "progress",
                      };
                      return (
                        <tr key={item.id}>
                          <td>
                            <Link href={`/app/cases/${item.id}`} className="ud-case-title">
                              <FolderOpen size={15} aria-hidden="true" />
                              <span>{item.title}</span>
                            </Link>
                          </td>
                          <td>
                            <span className="ud-cat-pill">{item.category}</span>
                          </td>
                          <td>
                            <span className={`ud-status-pill ${status.className}`}>
                              {status.label}
                            </span>
                          </td>
                          <td className="ud-date-cell">
                            {new Date(item.updatedAt).toLocaleDateString("en-US", {
                              month: "short",
                              day: "numeric",
                              year: "numeric",
                            })}
                          </td>
                          <td className="ud-action-cell">
                            <Link href={`/app/cases/${item.id}`} aria-label={`Open ${item.title}`}>
                              <ChevronRight size={16} />
                            </Link>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </div>

        {/* Right Side Column */}
        <aside className="ud-col-side">
          <section className="ud-card">
            <div className="ud-card-head">
              <h2 className="ud-help-heading">
                <Lightbulb size={18} className="ud-bulb" aria-hidden="true" />
                Quick Help &amp; Guidance
              </h2>
            </div>
            <div className="ud-help-list">
              {QUICK_HELP.map((item) => {
                const Icon = item.icon;
                return (
                  <Link href={item.href} key={item.label} className="ud-help-link">
                    <span className="ud-help-link-left">
                      <Icon size={16} aria-hidden="true" />
                      <span>{item.label}</span>
                    </span>
                    <ChevronRight size={15} aria-hidden="true" />
                  </Link>
                );
              })}
            </div>
          </section>

          <section className="ud-card ud-assist-card">
            <div className="ud-assist-title">
              <Binoculars size={20} aria-hidden="true" />
              <h3>Not sure where to start?</h3>
            </div>
            <p>
              Use the THEERVU Assistant to find the right option for your problem.
            </p>
            <button
              type="button"
              className="button small ud-assist-btn"
              onClick={openTheervuAssistant}
            >
              <MessageSquare size={15} aria-hidden="true" />
              <span>Ask THEERVU Assistant</span>
            </button>
          </section>
        </aside>
      </div>
    </div>
  );
}
