"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AlertCircle, Eye, EyeOff, Loader2, ShieldAlert } from "lucide-react";
import { LanguageSwitcher } from "@/components/navigation/language-switcher";

export default function AdminLoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setLoading(true);

    try {
      const res = await fetch("/api/v1/admin/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ email: email.trim(), password }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        setError(data.error?.message ?? data.detail?.message ?? data.error ?? "Unable to sign in as administrator.");
        return;
      }
      router.push("/admin");
      router.refresh();
    } catch {
      setError("Network error. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="form-wrap admin-login-wrap">
      <div className="admin-login-toolbar">
        <LanguageSwitcher variant="compact" />
      </div>
      <form className="form-card" onSubmit={handleSubmit}>
        <span className="eyebrow">
          <ShieldAlert size={13} aria-hidden="true" />
          Restricted access
        </span>
        <h1 className="form-title">Administrator sign in</h1>
        <p>
          Authorised staff only. Credentials are verified strictly against server environment secrets in <code>.env.local</code>.
        </p>

        {error && (
          <div className="alert-banner error" role="alert">
            <AlertCircle size={16} aria-hidden="true" />
            <span>{error}</span>
          </div>
        )}

        <div className="field">
          <label htmlFor="adminEmail">Staff email</label>
          <input
            id="adminEmail"
            type="email"
            autoComplete="username"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            required
          />
        </div>

        <div className="field">
          <label htmlFor="adminPassword">Password</label>
          <div className="password-wrap">
            <input
              id="adminPassword"
              type={showPassword ? "text" : "password"}
              autoComplete="current-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              required
            />
            <button
              type="button"
              className="password-toggle"
              onClick={() => setShowPassword((value) => !value)}
              aria-label={showPassword ? "Hide password" : "Show password"}
            >
              {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
            </button>
          </div>
        </div>

        <button className="button" type="submit" disabled={loading}>
          {loading ? (
            <span key="busy" className="btn-content">
              <Loader2 size={16} className="spin" aria-hidden="true" />
              <span>Verifying...</span>
            </span>
          ) : (
            <span key="idle" className="btn-content">
              <span>Admin sign in</span>
            </span>
          )}
        </button>

        <div className="form-note">
          <Link className="text-link" href="/">
            Return to public website
          </Link>
        </div>
      </form>
    </main>
  );
}
