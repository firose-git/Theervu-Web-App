import Link from "next/link";
import { UploadCloud } from "lucide-react";

export default function EvidenceStepPage() {
  return (
    <div className="ud-page">
      <div className="workspace-intro">
        <div>
          <span className="eyebrow">GUIDED PROBLEM JOURNEY</span>
          <h1 className="page-title">Add supporting evidence</h1>
          <p className="muted page-lead">
            Attach receipts, order details, screenshots, or PDFs to your saved case. You can also continue without documents if you do not have them ready yet.
          </p>
        </div>
      </div>

      <div className="ud-card">
        <div className="form-actions-row" style={{ justifyContent: "flex-start", marginTop: 0 }}>
          <Link className="button" href="/app/documents">
            <UploadCloud size={16} aria-hidden="true" />
            <span>Upload documents to a case</span>
          </Link>
          <Link className="button secondary" href="/app/problem/processing">
            Continue without uploading
          </Link>
        </div>
      </div>
    </div>
  );
}
