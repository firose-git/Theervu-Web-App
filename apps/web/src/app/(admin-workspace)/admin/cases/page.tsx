import { AdminCasesTable } from "@/components/admin/admin-cases-table";
import { readStore } from "@/lib/server/store";

export default function AdminCasesPage() {
  const store = readStore();
  const initialCases = store.cases.map(
    ({ id, title, category, userEmail, status, createdAt }) => ({
      id,
      title,
      category,
      userEmail,
      status,
      createdAt,
    })
  );

  return (
    <>
      <span className="eyebrow">ADMIN MODULE</span>
      <h1 className="page-title">Case management</h1>
      <p className="muted">
        Review user-submitted cases and update their status. Every change is logged to the audit trail.
      </p>

      <div className="admin-card section-gap">
        <AdminCasesTable initialCases={initialCases} />
      </div>
    </>
  );
}
