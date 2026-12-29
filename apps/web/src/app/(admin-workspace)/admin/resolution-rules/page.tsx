import {
  AdminRulesManager,
  type AdminResolutionRuleRow,
} from "@/components/admin/admin-rules-manager";
import { fetchFastApiSSR } from "@/lib/server/fastapi-ssr";

export default async function AdminResolutionRulesPage() {
  const data = await fetchFastApiSSR<{
    rules?: AdminResolutionRuleRow[];
    resolution_rules?: AdminResolutionRuleRow[];
  }>("/admin/resolution-rules");
  const rules = data?.rules ?? data?.resolution_rules ?? [];
  return (
    <>
      <span className="eyebrow">KNOWLEDGE &amp; RULES</span>
      <h1 className="page-title">Resolution rules</h1>
      <p className="muted">Manage versioned resolution workflows before approving them for users.</p>
      <div className="section-gap">
        <AdminRulesManager initialItems={rules} />
      </div>
    </>
  );
}
