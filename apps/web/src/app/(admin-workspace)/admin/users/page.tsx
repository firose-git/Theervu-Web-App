import { readStore, sanitizeUser } from "@/lib/server/store";

export default function AdminUsersPage() {
  const store = readStore();
  const users = store.users.map((user) => {
    const count = store.cases.filter((item) => item.userId === user.id).length;
    return sanitizeUser(user, count);
  });

  return (
    <>
      <span className="eyebrow">ADMIN MODULE</span>
      <h1 className="page-title">User management</h1>
      <p className="muted">
        Sanitised account records. Passwords and tokens are never displayed.
      </p>

      <div className="admin-card section-gap">
        {users.length === 0 ? (
          <p className="muted">No users registered yet.</p>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Email</th>
                  <th>Cases</th>
                  <th>Joined</th>
                </tr>
              </thead>
              <tbody>
                {users.map((user) => (
                  <tr key={user.id}>
                    <td>{user.fullName}</td>
                    <td>{user.email}</td>
                    <td>{user.caseCount}</td>
                    <td>{new Date(user.createdAt).toLocaleString()}</td>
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
