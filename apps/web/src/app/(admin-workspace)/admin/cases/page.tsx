import { AdminCasesTable } from "@/components/admin/admin-cases-table";
import { fetchFastApiSSR } from "@/lib/server/fastapi-ssr";
import type { CaseStatus } from "@/lib/server/store";

type FastApiAdminCase = {
  id?: string;
  case_reference?: string;
  title: string;
  category?: string;
  category_label?: string;
  user_email?: string;
  status: CaseStatus;
  created_at: string;
};

export default async function AdminCasesPage() {
  const data = await fetchFastApiSSR<{ cases: FastApiAdminCase[] }>("/admin/cases");
  const initialCases = (data?.cases ?? []).map((item) => ({
    id: item.id ?? item.case_reference ?? "",
    title: item.title,
    category: item.category ?? item.category_label ?? "",
    userEmail: item.user_email ?? "Owner",
    status: item.status,
    createdAt: item.created_at,
  }));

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
