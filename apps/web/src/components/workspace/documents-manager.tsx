"use client";

import { useRef, useState } from "react";
import Link from "next/link";
import { AlertCircle, CheckCircle2, Download, FileText, Loader2, Trash2, UploadCloud } from "lucide-react";
import { parseJsonResponse } from "@/lib/api/safe-json";
import type { StoredDocument } from "@/lib/server/store";

type CaseOption = { id: string; title: string };

function formatSize(bytes: number) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export function DocumentsManager({
  initialDocuments,
  cases,
  initialCaseId,
}: {
  initialDocuments: StoredDocument[];
  cases: CaseOption[];
  initialCaseId?: string;
}) {
  const defaultCaseId =
    initialCaseId && cases.some((c) => c.id === initialCaseId)
      ? initialCaseId
      : cases[0]?.id ?? "";

  const formRef = useRef<HTMLFormElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [documents, setDocuments] = useState(initialDocuments);
  const [caseId, setCaseId] = useState(defaultCaseId);
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [feedback, setFeedback] = useState<{ type: "error" | "success"; text: string } | null>(null);

  async function handleUpload(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setFeedback(null);
    if (!caseId) {
      setFeedback({ type: "error", text: "Create a case first before uploading documents." });
      return;
    }
    if (!file) {
      setFeedback({ type: "error", text: "Select a file to upload." });
      return;
    }

    setUploading(true);
    try {
      const buffer = await file.arrayBuffer();
      const bytes = new Uint8Array(buffer);
      let binary = "";
      for (let i = 0; i < bytes.length; i += 1) {
        binary += String.fromCharCode(bytes[i]);
      }
      const contentBase64 = btoa(binary);

      const res = await fetch("/api/v1/documents", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({
          case_id: caseId,
          filename: file.name,
          media_type: file.type || "application/octet-stream",
          content_base64: contentBase64,
        }),
      });
      const { data, isJson } = await parseJsonResponse<{
        error?: { message?: string } | string;
        detail?: { message?: string };
        document?: {
          id: string;
          case_id: string;
          original_name: string;
          media_type: string;
          size_bytes: number;
          status: string;
          uploaded_at: string;
        };
      }>(res);

      if (!res.ok) {
        const errMsg =
          typeof data.error === "string"
            ? data.error
            : data.error?.message ?? data.detail?.message;
        const fallback =
          res.status === 404 && !isJson
            ? "Upload route returned 404 (Not Found). Check that the FastAPI server is running."
            : `Upload failed (HTTP ${res.status}).`;
        setFeedback({ type: "error", text: errMsg ?? fallback });
        return;
      }

      if (!data.document) {
        setFeedback({ type: "error", text: "Upload completed with an unexpected response." });
        return;
      }

      const d = data.document;
      const uploadedDoc: StoredDocument = {
        id: d.id,
        caseId: d.case_id,
        userId: "",
        originalName: d.original_name,
        storedFileName: d.id,
        mimeType: d.media_type,
        sizeBytes: d.size_bytes,
        status: "uploaded",
        uploadedAt: d.uploaded_at,
      };
      setDocuments((prev) => [uploadedDoc, ...prev]);
      setFile(null);
      if (fileInputRef.current) fileInputRef.current.value = "";
      formRef.current?.reset();
      setCaseId(caseId);
      setFeedback({ type: "success", text: `Uploaded "${uploadedDoc.originalName}".` });
    } catch {
      setFeedback({
        type: "error",
        text: "Could not reach the upload endpoint. Check that the app server is running.",
      });
    } finally {
      setUploading(false);
    }
  }

  async function handleDelete(id: string) {
    setFeedback(null);
    try {
      const res = await fetch(`/api/v1/documents/${encodeURIComponent(id)}`, {
        method: "DELETE",
        credentials: "include",
      });
      const { data } = await parseJsonResponse<{ error?: { message?: string } | string }>(res);
      if (!res.ok) {
        const msg = typeof data.error === "string" ? data.error : data.error?.message;
        setFeedback({ type: "error", text: msg ?? `Unable to delete file (HTTP ${res.status}).` });
        return;
      }
      setDocuments((prev) => prev.filter((doc) => doc.id !== id));
    } catch {
      setFeedback({ type: "error", text: "Could not reach the server while deleting the file." });
    }
  }

  return (
    <div className="ud-page">
      <div className="workspace-intro">
        <div>
          <span className="eyebrow">PRIVATE EVIDENCE STORAGE</span>
          <h1 className="page-title">Documents</h1>
          <p className="muted">Upload supporting files linked directly to your cases. Files stay private to your account.</p>
        </div>
      </div>

      <section className="ud-card">
        <div className="card-header-row">
          <h2><UploadCloud size={18} /> Upload evidence</h2>
          <small className="muted">PDF, PNG, JPG, WEBP, TXT · Max 5 MB</small>
        </div>

        {cases.length === 0 ? (
          <div className="ud-empty-state">
            <p>Documents must belong to a case. Create your first case before uploading files.</p>
            <Link href="/app/problem/start" className="button small">Start a New Case</Link>
          </div>
        ) : (
          <form ref={formRef} className="ud-upload-form" onSubmit={handleUpload}>
            {feedback && (
              <div className={`alert-banner ${feedback.type}`} role="status">
                {feedback.type === "error" ? <AlertCircle size={15} /> : <CheckCircle2 size={15} />}
                <span>{feedback.text}</span>
              </div>
            )}
            <div className="form-grid-2">
              <div className="field">
                <label htmlFor="docCase">Attach to case</label>
                <select id="docCase" value={caseId} onChange={(e) => setCaseId(e.target.value)}>
                  {cases.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.id} — {c.title}
                    </option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label htmlFor="docFile">Select file</label>
                <input
                  ref={fileInputRef}
                  id="docFile"
                  type="file"
                  accept=".pdf,.png,.jpg,.jpeg,.webp,.txt"
                  onChange={(e) => setFile(e.target.files?.[0] ?? null)}
                  required
                />
              </div>
            </div>
            <button type="submit" className="button small" disabled={uploading}>
              {uploading ? (
                <span key="busy" className="btn-content">
                  <Loader2 size={14} className="spin" aria-hidden="true" />
                  <span>Uploading...</span>
                </span>
              ) : (
                <span key="idle" className="btn-content">
                  <UploadCloud size={15} aria-hidden="true" />
                  <span>Upload document</span>
                </span>
              )}
            </button>
          </form>
        )}
      </section>

      <section className="ud-card">
        <div className="card-header-row">
          <h2><FileText size={18} /> Your uploaded documents</h2>
          <span className="muted">{documents.length} file(s)</span>
        </div>
        {documents.length === 0 ? (
          <p className="muted">No documents uploaded yet.</p>
        ) : (
          <div className="table-wrap">
            <table className="ud-table">
              <thead>
                <tr>
                  <th>File name</th>
                  <th>Case</th>
                  <th>Size</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {documents.map((doc) => (
                  <tr key={doc.id}>
                    <td className="notranslate" translate="no"><strong>{doc.originalName}</strong></td>
                    <td>
                      <Link href={`/app/cases/${doc.caseId}`} className="text-link notranslate" translate="no">
                        {doc.caseId}
                      </Link>
                    </td>
                    <td>{formatSize(doc.sizeBytes)}</td>
                    <td><span className="ud-status-pill resolved">Uploaded</span></td>
                    <td>
                      <div className="ud-row-actions">
                        <a
                          href={`/api/v1/documents/${encodeURIComponent(doc.id)}`}
                          className="ud-mini-btn"
                          aria-label={`Download ${doc.originalName}`}
                        >
                          <Download size={14} />
                        </a>
                        <button
                          type="button"
                          className="icon-danger-btn"
                          onClick={() => handleDelete(doc.id)}
                          aria-label={`Delete ${doc.originalName}`}
                        >
                          <Trash2 size={14} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
