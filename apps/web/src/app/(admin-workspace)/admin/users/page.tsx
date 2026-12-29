import { fetchFastApiSSR } from "@/lib/server/fastapi-ssr";

type FastApiAdminUser = {
  id?: string;
  user_id?: string;
  full_name: string;
  email: string;
  case_count: number;
  created_at: string;
};

export default async function AdminUsersPage() {
  const data = await fetchFastApiSSR<{ users: FastApiAdminUser[] }>("/admin/users");
  const users = data?.users ?? [];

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
                {users.map((user, idx) => (
                  <tr key={user.id ?? user.user_id ?? idx}>
                    <td>{user.full_name}</td>
                    <td>{user.email}</td>
                    <td>{user.case_count}</td>
                    <td>{new Date(user.created_at).toLocaleString()}</td>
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
