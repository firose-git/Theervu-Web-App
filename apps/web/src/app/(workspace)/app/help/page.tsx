"use client";

import Link from "next/link";
import { HelpCircle, MessageSquare } from "lucide-react";
import { openTheervuAssistant } from "@/components/layout/user-workspace-shell";

const FAQS = [
  {
    q: "Do I need all my documents ready before starting a case?",
    a: "No. You can save a case as a Draft first and attach receipts, screenshots, or PDFs later from Documents or the case detail page.",
  },
  {
    q: "Does THEERVU submit complaints on my behalf?",
    a: "No. THEERVU helps you organise your facts, evidence, and next steps. You stay in complete control of whether and where to submit.",
  },
  {
    q: "Are my uploaded documents private?",
    a: "Yes. Every document is linked to your account and downloaded only through authenticated, ownership-verified requests.",
  },
  {
    q: "What is the difference between a Draft and Prepared case?",
    a: "A Draft is still being written by you. Prepared means your notes and checklist are organised — it does not mean an authority received it officially.",
  },
];

export default function WorkspaceHelpPage() {
  return (
    <div className="ud-page">
      <div className="workspace-intro">
        <div>
          <span className="eyebrow">HELP &amp; SUPPORT</span>
          <h1 className="page-title">Frequently asked questions</h1>
          <p className="muted">Clear answers about using your THEERVU workspace.</p>
        </div>
        <button type="button" className="button small" onClick={openTheervuAssistant}>
          <MessageSquare size={15} />
          Ask THEERVU Assistant
        </button>
      </div>

      <div className="ud-faq-grid">
        {FAQS.map((item) => (
          <article className="ud-card" key={item.q}>
            <h3 className="ud-faq-q"><HelpCircle size={16} /> {item.q}</h3>
            <p className="muted">{item.a}</p>
          </article>
        ))}
      </div>

      <div className="ud-card ud-disclaimer-card">
        <p>Need to review official references? Visit <Link href="/app/guides" className="text-link">Guides &amp; Resources</Link>.</p>
      </div>
    </div>
  );
}
