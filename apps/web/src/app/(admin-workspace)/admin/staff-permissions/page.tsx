import { AdminSettingsManager } from "@/components/admin/admin-settings-manager";
import { getAdminEnvCredentials } from "@/lib/server/auth";
import { fetchFastApiSSR } from "@/lib/server/fastapi-ssr";

type FastApiSettingsResponse = {
  settings?: {
    platform_name?: string;
    hero_announcement?: string;
    default_language?: "en" | "ta";
    maintenance_notice?: string;
  };
};

export default async function AdminSettingsPage() {
  const data = await fetchFastApiSSR<FastApiSettingsResponse>("/admin/settings");
  const envCheck = getAdminEnvCredentials();
  const s = data?.settings;
  return (
    <>
      <span className="eyebrow">SYSTEM &amp; SECURITY</span>
      <h1 className="page-title">System settings &amp; access</h1>
      <p className="muted">Manage platform defaults and confirm server-side security configuration without exposing secrets.</p>
      <div className="section-gap">
        <AdminSettingsManager
          initialSettings={{
            platformName: s?.platform_name ?? "THEERVU",
            heroAnnouncement: s?.hero_announcement ?? "Every problem deserves a solution",
            defaultLanguage: s?.default_language === "ta" ? "ta" : "en",
            maintenanceNotice: s?.maintenance_notice ?? "",
            updatedAt: new Date().toISOString(),
          }}
          security={{
            adminEnvConfigured: envCheck.configured,
            sessionSecretConfigured: Boolean(process.env.SESSION_SECRET?.trim()),
            cookieMode: "HttpOnly · SameSite=Lax · HMAC-SHA256",
            passwordHashing: "scrypt + random 16-byte salt",
          }}
        />
      </div>
    </>
  );
}
