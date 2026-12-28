import { AdminRulesManager } from "@/components/admin/admin-rules-manager";
import { readStore } from "@/lib/server/store";

export default function AdminResolutionRulesPage() {
  const store = readStore();
  return (
    <>
      <span className="eyebrow">KNOWLEDGE &amp; RULES</span>
      <h1 className="page-title">Resolution rules</h1>
      <p className="muted">Manage versioned resolution workflows before approving them for users.</p>
      <div className="section-gap">
        <AdminRulesManager initialItems={store.resolutionRules} />
      </div>
    </>
  );
}
