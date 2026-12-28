import Link from "next/link";
import { redirect } from "next/navigation";
import { Plus } from "lucide-react";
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

export default async function CasesPage() {
  const me = await fetchFastApiSSR<{ user: { id: string } }>("/auth/me");
  if (!me?.user) redirect("/login");

  const data = await fetchFastApiSSR<{
    cases: Array<{
      id: string;
      title: string;
      category: string;
      status: string;
      created_at: string;
    }>;
  }>("/cases");
  const cases = data?.cases ?? [];

  return (
    <>
      <div className="workspace-intro">
        <div>
          <span className="eyebrow">SAVED CASES</span>
          <h1 className="page-title">My cases</h1>
          <p className="muted">All cases saved privately to your account.</p>
        </div>
        <Link className="button" href="/app/problem/start">
          <Plus size={16} aria-hidden="true" />
          New case
        </Link>
      </div>

      {cases.length === 0 ? (
        <div className="content-card empty-inline">
          <p className="muted">No saved cases yet. Start by describing what happened.</p>
          <Link className="button" href="/app/problem/start">
            Start a problem
          </Link>
        </div>
      ) : (
        <div className="content-card">
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Reference</th>
                  <th>Title</th>
                  <th>Category</th>
                  <th>Status</th>
                  <th>Created</th>
                </tr>
              </thead>
              <tbody>
                {cases.map((item) => (
                  <tr key={item.id}>
                    <td>
                      <Link className="text-link" href={`/app/cases/${item.id}`}>
                        {item.id}
                      </Link>
                    </td>
                    <td>{item.title}</td>
                    <td>{item.category}</td>
                    <td>
                      <span className={`status-badge ${item.status}`}>
                        {STATUS_LABEL[item.status] ?? item.status}
                      </span>
                    </td>
                    <td>{new Date(item.created_at).toLocaleDateString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </>
  );
}
