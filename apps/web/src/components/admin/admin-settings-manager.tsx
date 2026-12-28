"use client";

import { useState } from "react";
import { CheckCircle2, ShieldCheck } from "lucide-react";
import type { SiteSettings } from "@/lib/server/store";

export function AdminSettingsManager({
  initialSettings,
  security,
}: {
  initialSettings: SiteSettings;
  security: {
    adminEnvConfigured: boolean;
    sessionSecretConfigured: boolean;
    cookieMode: string;
    passwordHashing: string;
  };
}) {
  const [platformName, setPlatformName] = useState(initialSettings.platformName);
  const [heroAnnouncement, setHeroAnnouncement] = useState(initialSettings.heroAnnouncement);
  const [defaultLanguage, setDefaultLanguage] = useState<"en" | "ta">(initialSettings.defaultLanguage);
  const [maintenanceNotice, setMaintenanceNotice] = useState(initialSettings.maintenanceNotice);
  const [saved, setSaved] = useState<string | null>(null);

  async function handleSave(event: React.FormEvent) {
    event.preventDefault();
    setSaved(null);
    const res = await fetch("/api/v1/admin/settings", {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({
        platform_name: platformName,
        hero_announcement: heroAnnouncement,
        default_language: defaultLanguage,
        maintenance_notice: maintenanceNotice,
      }),
    });
    const data = await res.json();
    if (!res.ok) return setSaved(data.error ?? "Unable to save settings.");
    setSaved("System settings saved.");
  }

  return (
    <div className="workspace-split admin-split">
      <form className="admin-card" onSubmit={handleSave}>
        <h2>Platform configuration</h2>
        {saved && (
          <div className="alert-banner success" role="status">
            <CheckCircle2 size={15} />
            <span>{saved}</span>
          </div>
        )}
        <div className="field">
          <label htmlFor="platformName">Platform name</label>
          <input id="platformName" value={platformName} onChange={(e) => setPlatformName(e.target.value)} required />
        </div>
        <div className="field">
          <label htmlFor="heroAnnouncement">Hero tagline</label>
          <input id="heroAnnouncement" value={heroAnnouncement} onChange={(e) => setHeroAnnouncement(e.target.value)} required />
        </div>
        <div className="field">
          <label htmlFor="defaultLanguage">Default language</label>
          <select id="defaultLanguage" value={defaultLanguage} onChange={(e) => setDefaultLanguage(e.target.value as "en" | "ta")}>
            <option value="en">English (EN)</option>
            <option value="ta">Tamil (தமிழ்)</option>
          </select>
        </div>
        <div className="field">
          <label htmlFor="maintenanceNotice">Maintenance notice (optional)</label>
          <input id="maintenanceNotice" value={maintenanceNotice} onChange={(e) => setMaintenanceNotice(e.target.value)} placeholder="Leave empty during normal operation" />
        </div>
        <button type="submit" className="button small">Save settings</button>
      </form>

      <section className="admin-card">
        <div className="card-header-row">
          <h2><ShieldCheck size={17} /> Security status</h2>
        </div>
        <dl className="security-status-list">
          <div>
            <dt>Admin .env.local credentials</dt>
            <dd><span className={`status-badge ${security.adminEnvConfigured ? "resolved" : "needs_info"}`}>{security.adminEnvConfigured ? "Configured" : "Missing"}</span></dd>
          </div>
          <div>
            <dt>SESSION_SECRET signing key</dt>
            <dd><span className={`status-badge ${security.sessionSecretConfigured ? "resolved" : "needs_info"}`}>{security.sessionSecretConfigured ? "Configured" : "Missing"}</span></dd>
          </div>
          <div>
            <dt>Session cookie policy</dt>
            <dd className="notranslate" translate="no">{security.cookieMode}</dd>
          </div>
          <div>
            <dt>Password hashing</dt>
            <dd className="notranslate" translate="no">{security.passwordHashing}</dd>
          </div>
        </dl>
      </section>
    </div>
  );
}
