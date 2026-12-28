import { AdminSourcesManager } from "@/components/admin/admin-sources-manager";
import { readStore } from "@/lib/server/store";

export default function AdminKnowledgeSourcesPage() {
  const store = readStore();
  return (
    <>
      <span className="eyebrow">KNOWLEDGE &amp; RULES</span>
      <h1 className="page-title">Knowledge sources</h1>
      <p className="muted">Track official legal references, jurisdiction, and verification status.</p>
      <div className="section-gap">
        <AdminSourcesManager initialItems={store.knowledgeSources} />
      </div>
    </>
  );
}
