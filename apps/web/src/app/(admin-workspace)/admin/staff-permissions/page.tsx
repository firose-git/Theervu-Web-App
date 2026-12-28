import { AdminSettingsManager } from "@/components/admin/admin-settings-manager";
import { getAdminEnvCredentials } from "@/lib/server/auth";
import { readStore } from "@/lib/server/store";

export default function AdminSettingsPage() {
  const store = readStore();
  const envCheck = getAdminEnvCredentials();
  return (
    <>
      <span className="eyebrow">SYSTEM &amp; SECURITY</span>
      <h1 className="page-title">System settings &amp; access</h1>
      <p className="muted">Manage platform defaults and confirm server-side security configuration without exposing secrets.</p>
      <div className="section-gap">
        <AdminSettingsManager
          initialSettings={store.settings}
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
