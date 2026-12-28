"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { CheckCircle2, FileText, UploadCloud } from "lucide-react";
import type { StoredDocument } from "@/lib/server/store";

export function CaseDetailActions({
  caseId,
  initialStatus,
  documents,
}: {
  caseId: string;
  initialStatus: string;
  documents: StoredDocument[];
}) {
  const router = useRouter();
  const [status, setStatus] = useState(initialStatus);
  const [updating, setUpdating] = useState(false);

  async function setCaseStatus(next: "draft" | "submitted" | "prepared" | "resolved") {
    setUpdating(true);
    try {
      const res = await fetch(`/api/v1/cases/${encodeURIComponent(caseId)}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ status: next }),
      });
      if (!res.ok) return;
      setStatus(next);
      router.refresh();
    } finally {
      setUpdating(false);
    }
  }

  return (
    <div className="ud-grid equal">
      <section className="ud-card">
        <div className="card-header-row">
          <h2><CheckCircle2 size={17} /> Progress actions</h2>
        </div>
        <p className="muted ud-small-copy">
          Mark your own progress clearly. A prepared case is not an officially submitted complaint.
        </p>
        <div className="ud-action-chips">
          <button type="button" className={`button small ${status === "draft" ? "" : "secondary"}`} disabled={updating} onClick={() => setCaseStatus("draft")}>
            Save as Draft
          </button>
          <button type="button" className={`button small ${status === "prepared" ? "" : "secondary"}`} disabled={updating} onClick={() => setCaseStatus("prepared")}>
            Mark Prepared
          </button>
          <button type="button" className={`button small ${status === "resolved" ? "" : "secondary"}`} disabled={updating} onClick={() => setCaseStatus("resolved")}>
            Mark Resolved
          </button>
        </div>
      </section>

      <section className="ud-card">
        <div className="card-header-row">
          <h2><FileText size={17} /> Linked documents ({documents.length})</h2>
          <Link href={`/app/documents?caseId=${encodeURIComponent(caseId)}`} className="text-link">
            <UploadCloud size={14} /> Upload / Manage
          </Link>
        </div>
        {documents.length === 0 ? (
          <p className="muted ud-small-copy">No evidence uploaded for this case yet.</p>
        ) : (
          <ul className="ud-clean-list">
            {documents.map((doc) => (
              <li key={doc.id}>
                <a className="text-link notranslate" translate="no" href={`/api/v1/documents/${encodeURIComponent(doc.id)}`}>
                  {doc.originalName}
                </a>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
