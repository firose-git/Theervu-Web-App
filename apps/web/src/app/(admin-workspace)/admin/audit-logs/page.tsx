import { readStore } from "@/lib/server/store";

export default function AdminAuditLogsPage() {
  const store = readStore();

  return (
    <>
      <span className="eyebrow">ADMIN MODULE</span>
      <h1 className="page-title">Audit and activity logs</h1>
      <p className="muted">
        Chronological record of authentication, password, case, and admin events.
      </p>

      <div className="admin-card section-gap">
        {store.auditLogs.length === 0 ? (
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
                {store.auditLogs.map((log) => (
                  <tr key={log.id}>
                    <td>{new Date(log.createdAt).toLocaleString()}</td>
                    <td>
                      <span className={`actor-badge ${log.actorType}`}>
                        {log.actorType}
                      </span>{" "}
                      {log.actorEmail}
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
