import { BookOpen, ClipboardCheck, FileText, ShieldCheck } from "lucide-react";
import { readStore } from "@/lib/server/store";

export default function GuidesPage() {
  const store = readStore();

  return (
    <div className="ud-page">
      <div className="workspace-intro">
        <div>
          <span className="eyebrow">GUIDES &amp; RESOURCES</span>
          <h1 className="page-title">Verified guidance &amp; checklists</h1>
          <p className="muted">
            Reference information is clearly labelled with its current verification status and update date.
          </p>
        </div>
      </div>

      <section id="authority" className="ud-card">
        <div className="card-header-row">
          <h2><BookOpen size={18} /> Official sources &amp; authorities</h2>
        </div>
        <div className="table-wrap">
          <table className="ud-table">
            <thead>
              <tr>
                <th>Source</th>
                <th>Jurisdiction</th>
                <th>Verification</th>
                <th>Last updated</th>
              </tr>
            </thead>
            <tbody>
              {store.knowledgeSources.map((src) => (
                <tr key={src.id}>
                  <td>
                    <a className="text-link" href={src.sourceUrl} target="_blank" rel="noreferrer">
                      {src.title}
                    </a>
                  </td>
                  <td>{src.jurisdiction}</td>
                  <td>
                    <span className={`ud-status-pill ${src.status === "verified" ? "resolved" : "awaiting"}`}>
                      {src.status.replace("_", " ")}
                    </span>
                  </td>
                  <td className="ud-date-cell">{new Date(src.updatedAt).toLocaleDateString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <div className="ud-grid equal">
        <section id="checklist" className="ud-card">
          <div className="card-header-row">
            <h2><ClipboardCheck size={18} /> Required documents checklist</h2>
          </div>
          <ul className="ud-clean-list">
            <li>Purchase invoice, receipt, or payment confirmation (UTR / transaction ID).</li>
            <li>Order ID, promised delivery date, or warranty card copy.</li>
            <li>Screenshots of seller emails, chats, or cancellation confirmations.</li>
            <li>Photos or videos showing product defects or missing items.</li>
            <li>Previous complaint reference numbers or service job sheets.</li>
          </ul>
        </section>

        <section id="templates" className="ud-card">
          <div className="card-header-row">
            <h2><FileText size={18} /> Complaint preparation structure</h2>
          </div>
          <ul className="ud-clean-list">
            <li><strong>Header:</strong> Your name, contact info, date, and business name.</li>
            <li><strong>Reference:</strong> Order/account number, date of purchase, amount paid.</li>
            <li><strong>Facts:</strong> Brief chronological summary of what happened.</li>
            <li><strong>Evidence:</strong> List of attached receipts, messages, and photos.</li>
            <li><strong>Request:</strong> Clear desired outcome and reasonable response deadline.</li>
          </ul>
        </section>
      </div>

      <section className="ud-card ud-disclaimer-card">
        <ShieldCheck size={18} />
        <p>
          THEERVU provides preparation and informational guidance only. It does not guarantee refunds, compensation, or legal outcomes, and does not submit complaints automatically on your behalf.
        </p>
      </section>
    </div>
  );
}
