import { redirect } from "next/navigation";
import { DocumentsManager } from "@/components/workspace/documents-manager";
import { fetchFastApiSSR } from "@/lib/server/fastapi-ssr";

export default async function DocumentsPage({
  searchParams,
}: {
  searchParams: Promise<{ caseId?: string }>;
}) {
  const me = await fetchFastApiSSR<{ user: { id: string } }>("/auth/me");
  if (!me?.user) redirect("/login");

  const { caseId } = await searchParams;
  const casesRes = await fetchFastApiSSR<{
    cases: Array<{ id: string; title: string }>;
  }>("/cases");
  const docsRes = await fetchFastApiSSR<{
    documents: Array<{
      id: string;
      case_id: string;
      original_name: string;
      media_type: string;
      size_bytes: number;
      status: string;
      uploaded_at: string;
    }>;
  }>("/documents");

  const cases = (casesRes?.cases ?? []).map((c) => ({ id: c.id, title: c.title }));
  const documents = (docsRes?.documents ?? []).map((d) => ({
    id: d.id,
    caseId: d.case_id,
    userId: me.user.id,
    originalName: d.original_name,
    storedFileName: d.id,
    mimeType: d.media_type,
    sizeBytes: d.size_bytes,
    status: (d.status === "validated" || d.status === "verified" ? "verified" : "uploaded") as "verified" | "uploaded",
    uploadedAt: d.uploaded_at,
  }));

  return (
    <DocumentsManager
      initialDocuments={documents}
      cases={cases}
      initialCaseId={caseId}
    />
  );
}
