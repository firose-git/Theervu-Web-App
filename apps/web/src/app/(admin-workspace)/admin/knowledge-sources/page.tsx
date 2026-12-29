import {
  AdminSourcesManager,
  type AdminKnowledgeSourceRow,
} from "@/components/admin/admin-sources-manager";
import { fetchFastApiSSR } from "@/lib/server/fastapi-ssr";

export default async function AdminKnowledgeSourcesPage() {
  const data = await fetchFastApiSSR<{
    sources?: AdminKnowledgeSourceRow[];
    knowledge_sources?: AdminKnowledgeSourceRow[];
  }>("/admin/knowledge-sources");
  const sources = data?.sources ?? data?.knowledge_sources ?? [];
  return (
    <>
      <span className="eyebrow">KNOWLEDGE &amp; RULES</span>
      <h1 className="page-title">Knowledge sources</h1>
      <p className="muted">Track official legal references, jurisdiction, and verification status.</p>
      <div className="section-gap">
        <AdminSourcesManager initialItems={sources} />
      </div>
    </>
  );
}
