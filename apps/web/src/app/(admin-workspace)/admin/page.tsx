import Link from "next/link";
import {
  Activity,
  BookOpen,
  CheckCircle2,
  FolderKanban,
  Scale,
  TrendingUp,
  Users,
} from "lucide-react";
import { fetchFastApiSSR } from "@/lib/server/fastapi-ssr";

const STATUS_LABEL: Record<string, string> = {
  draft: "Draft",
  submitted: "Submitted",
  in_review: "In review",
  needs_info: "Needs info",
  guidance_ready: "Guidance ready",
  prepared: "Prepared",
  resolved: "Resolved",
  closed: "Closed",
};

type OverviewResponse = {
  metrics?: {
    total_users?: number;
    total_cases?: number;
    open_cases?: number;
    resolved_cases?: number;
    published_sources?: number;
    active_rules?: number;
    pending_reviews?: number;
  };
  recent_cases?: {
    id?: string;
    case_reference?: string;
    title: string;
    category?: string;
    category_label?: string;
    status: string;
    created_at?: string;
  }[];
  recent_audit_logs?: {
    id?: string;
    audit_log_id?: string;
    action: string;
    actor_email: string;
    detail: string;
    created_at: string;
  }[];
};

function buildLast7Days(createdDates: string[]) {
  const days: { key: string; label: string; count: number }[] = [];
  const now = new Date();
  for (let i = 6; i >= 0; i -= 1) {
    const d = new Date(now);
    d.setDate(now.getDate() - i);
    const key = d.toISOString().slice(0, 10);
    const label = d.toLocaleDateString("en-US", { weekday: "short" });
    days.push({ key, label, count: 0 });
  }
  const map = new Map(days.map((d) => [d.key, d]));
  for (const iso of createdDates) {
    const key = iso.slice(0, 10);
    const bucket = map.get(key);
    if (bucket) bucket.count += 1;
  }
  return days;
}

export default async function AdminDashboard() {
  const overview = await fetchFastApiSSR<OverviewResponse>("/admin/overview");
  const categoriesData = await fetchFastApiSSR<{
    categories?: { id: string; name_en: string; category_code: string; active: boolean }[];
  }>("/admin/categories");

  const metrics = overview?.metrics ?? {};
  const recentCases = overview?.recent_cases ?? [];
  const recentLogs = overview?.recent_audit_logs ?? [];
  const categories = categoriesData?.categories ?? [];

  const totalUsers = metrics.total_users ?? 0;
  const totalCases = metrics.total_cases ?? recentCases.length;
  const resolvedCases =
    metrics.resolved_cases ??
    recentCases.filter((item) => item.status === "resolved" || item.status === "closed").length;
  const openCases = metrics.open_cases ?? Math.max(0, totalCases - resolvedCases);
  const resolutionRate = totalCases > 0 ? Math.round((resolvedCases / totalCases) * 100) : 0;

  const publishedSources = metrics.published_sources ?? 0;
  const activeRules = metrics.active_rules ?? 0;
  const pendingReviews = metrics.pending_reviews ?? 0;

  const trendDays = buildLast7Days(
    recentCases.map((c) => c.created_at ?? "").filter(Boolean)
  );
  const maxTrend = Math.max(1, ...trendDays.map((d) => d.count));

  const categoryCounts = categories.map((cat) => ({
    name: cat.name_en,
    count: recentCases.filter(
      (c) =>
        (c.category ?? c.category_label ?? "") === cat.category_code ||
        (c.category ?? c.category_label ?? "") === cat.name_en
    ).length,
    active: cat.active,
  }));
  const maxCat = Math.max(1, ...categoryCounts.map((c) => c.count));

  return (
    <>
      <div className="admin-hero-row">
        <div>
          <span className="eyebrow">ENV-PROTECTED DASHBOARD</span>
          <h1 className="page-title">Overview &amp; performance</h1>
          <p className="muted">
            Real-time metrics across users, cases, knowledge sources, rules, reviews, and system logs.
          </p>
        </div>
        <div className="admin-quick-links">
          <Link className="button small" href="/admin/cases">Manage cases</Link>
          <Link className="button small secondary" href="/admin/knowledge-sources">Review sources</Link>
        </div>
      </div>

      {/* Primary KPI Strip */}
      <div className="dashboard-grid admin-stats-grid">
        <div className="admin-card metric-card">
          <div className="metric-top">
            <span className="metric-label">Registered users</span>
            <span className="metric-icon"><Users size={16} /></span>
          </div>
          <strong className="metric-value">{totalUsers}</strong>
          <small className="metric-sub">Sanitised active accounts</small>
        </div>

        <div className="admin-card metric-card">
          <div className="metric-top">
            <span className="metric-label">Total cases</span>
            <span className="metric-icon"><FolderKanban size={16} /></span>
          </div>
          <strong className="metric-value">{totalCases}</strong>
          <small className="metric-sub">{openCases} open · {resolvedCases} resolved</small>
        </div>

        <div className="admin-card metric-card">
          <div className="metric-top">
            <span className="metric-label">Resolution rate</span>
            <span className="metric-icon"><CheckCircle2 size={16} /></span>
          </div>
          <strong className="metric-value">{resolutionRate}%</strong>
          <small className="metric-sub">Completed vs total cases</small>
        </div>

        <div className="admin-card metric-card">
          <div className="metric-top">
            <span className="metric-label">Pending reviews</span>
            <span className="metric-icon"><Activity size={16} /></span>
          </div>
          <strong className="metric-value">{pendingReviews}</strong>
          <small className="metric-sub">Awaiting staff moderation</small>
        </div>
      </div>

      {/* Analytics Row: Case Trends + Issue Category Breakdown */}
      <div className="workspace-split admin-analytics-grid">
        <section className="admin-card">
          <div className="card-header-row">
            <h2><TrendingUp size={17} aria-hidden="true" /> Case trends (last 7 days)</h2>
            <span className="muted chart-meta">{totalCases} total</span>
          </div>
          <div className="trend-chart" role="img" aria-label="Case creation trend over the last 7 days">
            {trendDays.map((day) => {
              const heightPct = day.count === 0 ? 8 : Math.max(18, Math.round((day.count / maxTrend) * 100));
              return (
                <div className="trend-col" key={day.key} title={`${day.key}: ${day.count} case(s)`}>
                  <span className="trend-count">{day.count}</span>
                  <div className="trend-bar-track">
                    <div
                      className={`trend-bar ${day.count > 0 ? "filled" : ""}`}
                      style={{ height: `${heightPct}%` }}
                    />
                  </div>
                  <span className="trend-label">{day.label}</span>
                </div>
              );
            })}
          </div>
        </section>

        <section className="admin-card">
          <div className="card-header-row">
            <h2>Issue categories</h2>
            <Link className="text-link" href="/admin/categories">Edit</Link>
          </div>
          <div className="category-bars">
            {categoryCounts.slice(0, 6).map((cat) => {
              const pct = cat.count === 0 ? 4 : Math.max(8, Math.round((cat.count / maxCat) * 100));
              return (
                <div className="cat-bar-row" key={cat.name}>
                  <div className="cat-bar-head">
                    <span>{cat.name}</span>
                    <strong>{cat.count}</strong>
                  </div>
                  <div className="cat-bar-track">
                    <div
                      className={`cat-bar-fill ${cat.count > 0 ? "filled" : ""}`}
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </section>
      </div>

      {/* Knowledge & Rules Snapshot */}
      <div className="admin-mini-grid">
        <Link href="/admin/knowledge-sources" className="admin-card mini-module-card">
          <span className="metric-icon"><BookOpen size={17} /></span>
          <div>
            <strong>Knowledge sources</strong>
            <p className="muted">{publishedSources} published</p>
          </div>
        </Link>
        <Link href="/admin/resolution-rules" className="admin-card mini-module-card">
          <span className="metric-icon"><Scale size={17} /></span>
          <div>
            <strong>Resolution rules</strong>
            <p className="muted">{activeRules} active</p>
          </div>
        </Link>
        <Link href="/admin/content" className="admin-card mini-module-card">
          <span className="metric-icon"><CheckCircle2 size={17} /></span>
          <div>
            <strong>Content &amp; reviews</strong>
            <p className="muted">{pendingReviews} pending</p>
          </div>
        </Link>
      </div>

      {/* Recent Cases + Activity Logs */}
      <div className="workspace-split admin-split">
        <section className="admin-card">
          <div className="card-header-row">
            <h2>Recent cases</h2>
            <Link className="text-link" href="/admin/cases">Manage all</Link>
          </div>
          {recentCases.length === 0 ? (
            <p className="muted">No cases submitted yet. Cases created by users appear here live.</p>
          ) : (
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Title</th>
                    <th>Category</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {recentCases.slice(0, 6).map((item, idx) => (
                    <tr key={item.id ?? item.case_reference ?? idx}>
                      <td className="notranslate" translate="no">{item.id ?? item.case_reference}</td>
                      <td>{item.title}</td>
                      <td>{item.category ?? item.category_label}</td>
                      <td>
                        <span className={`status-badge ${item.status}`}>
                          {STATUS_LABEL[item.status] ?? item.status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        <section className="admin-card">
          <div className="card-header-row">
            <h2>Audit activity</h2>
            <Link className="text-link" href="/admin/audit-logs">Full log</Link>
          </div>
          {recentLogs.length === 0 ? (
            <p className="muted">No activity recorded yet.</p>
          ) : (
            <ul className="activity-list">
              {recentLogs.slice(0, 6).map((log, idx) => (
                <li key={log.id ?? log.audit_log_id ?? idx}>
                  <strong className="notranslate" translate="no">{log.action}</strong>
                  <span className="notranslate" translate="no">{log.actor_email} · {log.detail}</span>
                  <small>{new Date(log.created_at).toLocaleString()}</small>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </>
  );
}
