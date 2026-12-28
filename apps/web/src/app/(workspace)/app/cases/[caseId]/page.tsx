import Link from "next/link";
import { notFound, redirect } from "next/navigation";
import { ArrowLeft } from "lucide-react";
import { CaseDetailActions } from "@/components/workspace/case-detail-actions";
import { fetchFastApiSSR } from "@/lib/server/fastapi-ssr";

const STATUS_LABEL: Record<string, string> = {
  draft: "Draft",
  submitted: "In Progress",
  in_review: "In Progress",
  needs_info: "Awaiting Info",
  guidance_ready: "Guidance Ready",
  prepared: "Prepared",
  resolved: "Resolved",
  closed: "Closed",
};

export default async function CaseDetailsPage({
  params,
}: {
  params: Promise<{ caseId: string }>;
}) {
  const me = await fetchFastApiSSR<{ user: { id: string } }>("/auth/me");
  if (!me?.user) redirect("/login");

  const { caseId } = await params;
  const caseRes = await fetchFastApiSSR<{
    case: {
      id: string;
      case_id: string;
      title: string;
      category: string;
      status: string;
      incident_date: string;
      amount: string;
      expected_outcome: string;
      description: string;
      updated_at: string;
    };
  }>(`/cases/${encodeURIComponent(caseId)}`);
  if (!caseRes?.case) notFound();
  const item = caseRes.case;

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
  }>(`/documents?case_id=${encodeURIComponent(item.id)}`);

  const docs = (docsRes?.documents ?? []).map((d) => ({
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
    <div className="ud-page">
      <Link className="text-link back-link" href="/app/cases">
        <ArrowLeft size={15} aria-hidden="true" />
        Back to my cases
      </Link>

      <div className="workspace-intro">
        <div>
          <span className="eyebrow notranslate" translate="no">CASE {item.id}</span>
          <h1 className="page-title">{item.title}</h1>
          <p className="muted">{item.category}</p>
        </div>
        <span className={`ud-status-pill ${item.status === "submitted" || item.status === "in_review" ? "progress" : item.status}`}>
          {STATUS_LABEL[item.status] ?? item.status}
        </span>
      </div>

      <div className="ud-card case-detail-card">
        <dl className="detail-grid">
          <div>
            <dt>Incident date</dt>
            <dd>{item.incident_date || "Not provided"}</dd>
          </div>
          <div>
            <dt>Amount involved</dt>
            <dd>{item.amount || "Not provided"}</dd>
          </div>
          <div>
            <dt>Expected outcome</dt>
            <dd>{item.expected_outcome || "Not specified"}</dd>
          </div>
          <div>
            <dt>Last updated</dt>
            <dd>{new Date(item.updated_at).toLocaleString()}</dd>
          </div>
        </dl>

        <hr className="soft-divider" />
        <h3>Problem description</h3>
        <p className="case-description">{item.description}</p>
      </div>

      <CaseDetailActions caseId={item.id} initialStatus={item.status} documents={docs} />
    </div>
  );
}
