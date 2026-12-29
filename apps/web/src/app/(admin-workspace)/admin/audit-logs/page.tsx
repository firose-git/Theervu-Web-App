import { fetchFastApiSSR } from "@/lib/server/fastapi-ssr";

type FastApiAuditLog = {
  id?: string;
  audit_log_id?: string;
  actor_type: string;
  actor_email: string;
  action: string;
  detail: string;
  created_at: string;
};

export default async function AdminAuditLogsPage() {
  const data = await fetchFastApiSSR<{
    logs?: FastApiAuditLog[];
    audit_logs?: FastApiAuditLog[];
  }>("/admin/audit-logs");
  const auditLogs = data?.logs ?? data?.audit_logs ?? [];

  return (
    <>
      <span className="eyebrow">ADMIN MODULE</span>
      <h1 className="page-title">Audit and activity logs</h1>
      <p className="muted">
        Chronological record of authentication, password, case, and admin events.
      </p>

      <div className="admin-card section-gap">
        {auditLogs.length === 0 ? (
          <p className="muted">No audit events recorded yet.</p>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Time</th>
                  <th>Actor</th>
                  <th>Action</th>
                  <th>Details</th>
                </tr>
              </thead>
              <tbody>
                {auditLogs.map((log, idx) => (
                  <tr key={log.id ?? log.audit_log_id ?? idx}>
                    <td>{new Date(log.created_at).toLocaleString()}</td>
                    <td>
                      <span className={`actor-badge ${log.actor_type}`}>
                        {log.actor_type}
                      </span>{" "}
                      {log.actor_email}
                    </td>
                    <td><code>{log.action}</code></td>
                    <td>{log.detail}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </>
  );
}
