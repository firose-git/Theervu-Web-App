"use client";

import { useState } from "react";
import { AlertCircle, CheckCircle2, KeyRound, Loader2, ShieldCheck, User } from "lucide-react";
import { LanguageSwitcher } from "@/components/navigation/language-switcher";

export function AccountPanel({
  user,
}: {
  user: { fullName: string; email: string; createdAt: string };
}) {
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [status, setStatus] = useState<{ type: "error" | "success"; text: string } | null>(null);
  const [saving, setSaving] = useState(false);

  async function handleChangePassword(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setStatus(null);
    if (newPassword !== confirmPassword) {
      setStatus({ type: "error", text: "New passwords do not match." });
      return;
    }

    setSaving(true);
    try {
      const res = await fetch("/api/v1/auth/change-password", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({
          current_password: currentPassword,
          new_password: newPassword,
          confirm_password: confirmPassword,
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        const firstField = data.fieldErrors ? Object.values(data.fieldErrors)[0] : undefined;
        setStatus({ type: "error", text: String(firstField ?? data.error ?? "Unable to update password.") });
        return;
      }
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
      setStatus({ type: "success", text: "Your password has been updated." });
    } catch {
      setStatus({ type: "error", text: "Network error. Please try again." });
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="ud-page">
      <div className="workspace-intro">
        <div>
          <span className="eyebrow">MY ACCOUNT</span>
          <h1 className="page-title">Profile &amp; security</h1>
          <p className="muted">Manage your account details, preferred language, and password.</p>
        </div>
      </div>

      <div className="ud-grid equal">
        <section className="ud-card">
          <div className="card-header-row">
            <h2><User size={18} /> Account profile</h2>
          </div>
          <dl className="security-status-list">
            <div>
              <dt>Display name</dt>
              <dd className="notranslate" translate="no">{user.fullName}</dd>
            </div>
            <div>
              <dt>Email address</dt>
              <dd className="notranslate" translate="no">{user.email}</dd>
            </div>
            <div>
              <dt>Member since</dt>
              <dd>{new Date(user.createdAt).toLocaleDateString()}</dd>
            </div>
            <div>
              <dt>Preferred language</dt>
              <dd><LanguageSwitcher variant="compact" /></dd>
            </div>
          </dl>

          <div className="ud-security-note">
            <ShieldCheck size={16} />
            <span>Your session uses an HttpOnly signed cookie and your password is stored with scrypt hashing.</span>
          </div>
        </section>

        <section className="ud-card">
          <div className="card-header-row">
            <h2><KeyRound size={18} /> Password &amp; security</h2>
          </div>
          {status && (
            <div className={`alert-banner ${status.type}`} role="status">
              {status.type === "error" ? <AlertCircle size={15} /> : <CheckCircle2 size={15} />}
              <span>{status.text}</span>
            </div>
          )}
          <form className="compact-form" onSubmit={handleChangePassword}>
            <div className="field">
              <label htmlFor="accCurrentPassword">Current password</label>
              <input id="accCurrentPassword" type="password" autoComplete="current-password" value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} required />
            </div>
            <div className="field">
              <label htmlFor="accNewPassword">New password</label>
              <input id="accNewPassword" type="password" autoComplete="new-password" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} required />
            </div>
            <div className="field">
              <label htmlFor="accConfirmPassword">Confirm new password</label>
              <input id="accConfirmPassword" type="password" autoComplete="new-password" value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} required />
            </div>
            <button type="submit" className="button small" disabled={saving}>
              {saving ? (
                <span key="busy" className="btn-content">
                  <Loader2 size={14} className="spin" aria-hidden="true" />
                  <span>Updating...</span>
                </span>
              ) : (
                <span key="idle" className="btn-content">
                  <span>Update password</span>
                </span>
              )}
            </button>
          </form>
        </section>
      </div>
    </div>
  );
}
