"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { AlertCircle, ArrowRight, FileText, Loader2 } from "lucide-react";

const CATEGORIES = [
  "Product not delivered",
  "Refund or replacement",
  "Defective product",
  "Warranty and repairs",
  "Billing or overcharging",
  "Service quality issue",
];

export default function StartProblemPage() {
  const router = useRouter();
  const [title, setTitle] = useState("");
  const [category, setCategory] = useState(CATEGORIES[0]);
  const [incidentDate, setIncidentDate] = useState("");
  const [amount, setAmount] = useState("");
  const [description, setDescription] = useState("");
  const [expectedOutcome, setExpectedOutcome] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState<"draft" | "submitted" | null>(null);

  async function submitCase(status: "draft" | "submitted") {
    setError(null);
    if (title.trim().length < 4) {
      setError("Give your problem a short title (at least 4 characters).");
      return;
    }
    if (description.trim().length < 15) {
      setError("Describe what happened in at least 15 characters.");
      return;
    }

    setSubmitting(status);
    try {
      const res = await fetch("/api/v1/cases", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({
          title,
          category,
          incident_date: incidentDate,
          amount,
          description,
          expected_outcome: expectedOutcome,
          locale: "en",
          status,
        }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        const firstField = data.fieldErrors ? Object.values(data.fieldErrors)[0] : undefined;
        setError(String(firstField ?? data.error?.message ?? data.detail?.message ?? data.error ?? "Unable to save case."));
        return;
      }
      router.push(`/app/cases/${data.case.id}`);
      router.refresh();
    } catch {
      setError("Network error. Please try again.");
    } finally {
      setSubmitting(null);
    }
  }

  return (
    <div className="ud-page">
      <div className="workspace-intro">
        <div>
          <span className="eyebrow">GUIDED PROBLEM JOURNEY</span>
          <h1 className="page-title">Start a new case</h1>
          <p className="muted page-lead">
            Describe what happened in Tamil or English. You can save as a draft even if your documents are not ready yet.
          </p>
        </div>
      </div>

      <form
        className="ud-card case-form"
        onSubmit={(event) => {
          event.preventDefault();
          submitCase("submitted");
        }}
      >
        {error && (
          <div className="alert-banner error" role="alert">
            <AlertCircle size={16} aria-hidden="true" />
            <span>{error}</span>
          </div>
        )}

        <div className="form-grid-2">
          <div className="field">
            <label htmlFor="caseTitle">Short problem title</label>
            <input
              id="caseTitle"
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              placeholder="e.g. Refund pending for cancelled order"
              minLength={4}
              maxLength={120}
              required
            />
          </div>

          <div className="field">
            <label htmlFor="caseCategory">Category</label>
            <select
              id="caseCategory"
              value={category}
              onChange={(event) => setCategory(event.target.value)}
            >
              {CATEGORIES.map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="form-grid-2">
          <div className="field">
            <label htmlFor="incidentDate">When did it happen? (optional)</label>
            <input
              id="incidentDate"
              type="date"
              value={incidentDate}
              onChange={(event) => setIncidentDate(event.target.value)}
            />
          </div>

          <div className="field">
            <label htmlFor="amount">Amount involved (optional)</label>
            <input
              id="amount"
              value={amount}
              onChange={(event) => setAmount(event.target.value)}
              placeholder="e.g. ₹2,499"
              maxLength={40}
            />
          </div>
        </div>

        <div className="field">
          <label htmlFor="caseDescription">What happened?</label>
          <textarea
            id="caseDescription"
            rows={5}
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            placeholder="Share key facts, seller responses, order IDs, and what you already tried."
            minLength={15}
            maxLength={3000}
            required
          />
        </div>

        <div className="field">
          <label htmlFor="expectedOutcome">What outcome are you seeking? (optional)</label>
          <input
            id="expectedOutcome"
            value={expectedOutcome}
            onChange={(event) => setExpectedOutcome(event.target.value)}
            placeholder="e.g. Full refund, replacement unit, or warranty repair"
            maxLength={400}
          />
        </div>

        <div className="form-actions-row">
          <Link className="button secondary" href="/app">
            Cancel
          </Link>
          <button
            type="button"
            className="button secondary"
            disabled={submitting !== null}
            onClick={() => submitCase("draft")}
          >
            {submitting === "draft" ? (
              <span key="draft-busy" className="btn-content">
                <Loader2 size={15} className="spin" aria-hidden="true" />
                <span>Saving draft...</span>
              </span>
            ) : (
              <span key="draft-idle" className="btn-content">
                <FileText size={15} aria-hidden="true" />
                <span>Save as Draft</span>
              </span>
            )}
          </button>
          <button type="submit" className="button" disabled={submitting !== null}>
            {submitting === "submitted" ? (
              <span key="sub-busy" className="btn-content">
                <Loader2 size={16} className="spin" aria-hidden="true" />
                <span>Saving case...</span>
              </span>
            ) : (
              <span key="sub-idle" className="btn-content">
                <span>Save &amp; review case</span>
                <ArrowRight size={16} aria-hidden="true" />
              </span>
            )}
          </button>
        </div>
      </form>
    </div>
  );
}
