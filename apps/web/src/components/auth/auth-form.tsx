"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { AlertCircle, CheckCircle2, Eye, EyeOff, Loader2 } from "lucide-react";

type AuthMode = "login" | "register" | "forgot";

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function checkPasswordRules(password: string) {
  return {
    length: password.length >= 8,
    lower: /[a-z]/.test(password),
    upper: /[A-Z]/.test(password),
    number: /[0-9]/.test(password),
  };
}

function PasswordInput({
  id,
  name,
  label,
  value,
  onChange,
  autoComplete,
  error,
}: {
  id: string;
  name: string;
  label: string;
  value: string;
  onChange: (value: string) => void;
  autoComplete: string;
  error?: string;
}) {
  const [visible, setVisible] = useState(false);

  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      <div className="password-wrap">
        <input
          id={id}
          name={name}
          type={visible ? "text" : "password"}
          autoComplete={autoComplete}
          value={value}
          onChange={(event) => onChange(event.target.value)}
          aria-invalid={Boolean(error)}
          required
        />
        <button
          type="button"
          className="password-toggle"
          onClick={() => setVisible((current) => !current)}
          aria-label={visible ? `Hide ${label.toLowerCase()}` : `Show ${label.toLowerCase()}`}
        >
          {visible ? <EyeOff size={16} /> : <Eye size={16} />}
        </button>
      </div>
      {error && <span className="field-error">{error}</span>}
    </div>
  );
}

export function AuthForm({ mode }: { mode: AuthMode }) {
  const router = useRouter();
  const searchParams = useSearchParams();
  const nextPathRaw = searchParams.get("next") ?? "/app";
  const nextPath = nextPathRaw.startsWith("/app") ? nextPathRaw : "/app";
  const resetSuccess = searchParams.get("reset") === "1";

  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [resetStep, setResetStep] = useState<"request" | "confirm">("request");
  const [resetToken, setResetToken] = useState("");
  const [devTokenNotice, setDevTokenNotice] = useState<string | null>(null);

  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [serverError, setServerError] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(
    mode === "login" && resetSuccess
      ? "Your password has been reset. Sign in with your new password."
      : null
  );
  const [loading, setLoading] = useState(false);

  const rules = checkPasswordRules(password);
  const showRules = mode === "register" || (mode === "forgot" && resetStep === "confirm");

  const title =
    mode === "login"
      ? "Welcome back"
      : mode === "register"
        ? "Create your account"
        : resetStep === "request"
          ? "Recover your account"
          : "Set a new password";

  const description =
    mode === "login"
      ? "Sign in to access your saved THEERVU cases and workspace."
      : mode === "register"
        ? "Create a private account to save cases, track progress, and prepare your resolution plan."
        : resetStep === "request"
          ? "Enter your registered email address to request a one-time reset code."
          : "Enter the reset code and choose a strong new password.";

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setServerError(null);
    setSuccessMessage(null);
    const localErrors: Record<string, string> = {};

    if (mode === "register") {
      if (fullName.trim().length < 2) localErrors.fullName = "Enter your full name (min 2 characters).";
      if (!EMAIL_PATTERN.test(email.trim())) localErrors.email = "Enter a valid email address.";
      if (!rules.length || !rules.lower || !rules.upper || !rules.number) {
        localErrors.password = "Use 8+ chars with uppercase, lowercase, and a number.";
      }
      if (password !== confirmPassword) localErrors.confirmPassword = "Passwords do not match.";
    } else if (mode === "login") {
      if (!EMAIL_PATTERN.test(email.trim())) localErrors.email = "Enter a valid email address.";
      if (!password) localErrors.password = "Enter your password.";
    } else if (resetStep === "request") {
      if (!EMAIL_PATTERN.test(email.trim())) localErrors.email = "Enter a valid email address.";
    } else {
      if (resetToken.trim().length < 16) localErrors.token = "Enter the reset code.";
      if (!rules.length || !rules.lower || !rules.upper || !rules.number) {
        localErrors.newPassword = "Use 8+ chars with uppercase, lowercase, and a number.";
      }
      if (password !== confirmPassword) localErrors.confirmPassword = "Passwords do not match.";
    }

    setFieldErrors(localErrors);
    if (Object.keys(localErrors).length > 0) return;

    setLoading(true);
    try {
      if (mode === "login") {
        const res = await fetch("/api/v1/auth/login", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          credentials: "include",
          body: JSON.stringify({ email: email.trim(), password }),
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) {
          setServerError(data.error?.message ?? data.detail?.message ?? data.error ?? "Unable to sign in.");
          if (data.fieldErrors) setFieldErrors(data.fieldErrors);
          return;
        }
        router.push(nextPath);
        router.refresh();
        return;
      }

      if (mode === "register") {
        const res = await fetch("/api/v1/auth/register", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          credentials: "include",
          body: JSON.stringify({
            full_name: fullName.trim(),
            email: email.trim(),
            password,
            confirm_password: confirmPassword,
            preferred_locale: "en",
          }),
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) {
          setServerError(data.error?.message ?? data.detail?.message ?? data.error ?? "Unable to create account.");
          if (data.fieldErrors) setFieldErrors(data.fieldErrors);
          return;
        }
        router.push(nextPath);
        router.refresh();
        return;
      }

      if (resetStep === "request") {
        const res = await fetch("/api/v1/auth/forgot-password", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          credentials: "include",
          body: JSON.stringify({ email: email.trim() }),
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) {
          setServerError(data.error?.message ?? data.detail?.message ?? data.error ?? "Unable to start password reset.");
          if (data.fieldErrors) setFieldErrors(data.fieldErrors);
          return;
        }
        setSuccessMessage(data.message);
        const devTok = data.dev_reset_token ?? data.devResetToken;
        if (devTok) {
          setResetToken(devTok);
          setDevTokenNotice(
            data.devNotice ??
              "Local dev mode: reset code prefilled because email delivery is not configured yet."
          );
        } else {
          setDevTokenNotice(null);
        }
        setResetStep("confirm");
        return;
      }

      const res = await fetch("/api/v1/auth/reset-password", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({
          token: resetToken.trim(),
          new_password: password,
          confirm_password: confirmPassword,
        }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        setServerError(data.error?.message ?? data.detail?.message ?? data.error ?? "Unable to reset password.");
        if (data.fieldErrors) setFieldErrors(data.fieldErrors);
        return;
      }
      router.push("/login?reset=1");
      router.refresh();
    } catch {
      setServerError("Network error. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="form-wrap">
      <form className="form-card" onSubmit={handleSubmit} noValidate>
        <span className="eyebrow">THEERVU account</span>
        <h1 className="form-title">{title}</h1>
        <p>{description}</p>

        {serverError && (
          <div className="alert-banner error" role="alert">
            <AlertCircle size={16} aria-hidden="true" />
            <span>{serverError}</span>
          </div>
        )}

        {successMessage && (
          <div className="alert-banner success" role="status">
            <CheckCircle2 size={16} aria-hidden="true" />
            <span>{successMessage}</span>
          </div>
        )}

        {devTokenNotice && resetStep === "confirm" && (
          <div className="alert-banner info" role="note">
            <span>{devTokenNotice}</span>
          </div>
        )}

        {mode === "register" && (
          <div className="field">
            <label htmlFor="fullName">Full name</label>
            <input
              id="fullName"
              name="fullName"
              autoComplete="name"
              value={fullName}
              onChange={(event) => setFullName(event.target.value)}
              aria-invalid={Boolean(fieldErrors.fullName)}
              required
            />
            {fieldErrors.fullName && <span className="field-error">{fieldErrors.fullName}</span>}
          </div>
        )}

        {(mode !== "forgot" || resetStep === "request") && (
          <div className="field">
            <label htmlFor="email">Email address</label>
            <input
              id="email"
              name="email"
              type="email"
              autoComplete="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              aria-invalid={Boolean(fieldErrors.email)}
              required
            />
            {fieldErrors.email && <span className="field-error">{fieldErrors.email}</span>}
          </div>
        )}

        {mode === "forgot" && resetStep === "confirm" && (
          <div className="field">
            <label htmlFor="resetToken">One-time reset code</label>
            <input
              id="resetToken"
              name="resetToken"
              value={resetToken}
              onChange={(event) => setResetToken(event.target.value)}
              placeholder="Paste your reset code"
              aria-invalid={Boolean(fieldErrors.token)}
              required
            />
            {fieldErrors.token && <span className="field-error">{fieldErrors.token}</span>}
          </div>
        )}

        {(mode !== "forgot" || resetStep === "confirm") && (
          <PasswordInput
            id="password"
            name="password"
            label={mode === "forgot" ? "New password" : "Password"}
            value={password}
            onChange={setPassword}
            autoComplete={mode === "login" ? "current-password" : "new-password"}
            error={fieldErrors.password ?? fieldErrors.newPassword}
          />
        )}

        {showRules && (
          <ul className="password-rules" aria-label="Password requirements">
            <li className={rules.length ? "met" : ""}>8+ characters</li>
            <li className={rules.upper ? "met" : ""}>Uppercase letter</li>
            <li className={rules.lower ? "met" : ""}>Lowercase letter</li>
            <li className={rules.number ? "met" : ""}>Number</li>
          </ul>
        )}

        {(mode === "register" || (mode === "forgot" && resetStep === "confirm")) && (
          <PasswordInput
            id="confirmPassword"
            name="confirmPassword"
            label={mode === "forgot" ? "Confirm new password" : "Confirm password"}
            value={confirmPassword}
            onChange={setConfirmPassword}
            autoComplete="new-password"
            error={fieldErrors.confirmPassword}
          />
        )}

        <button className="button" type="submit" disabled={loading}>
          {loading ? (
            <span key="busy" className="btn-content">
              <Loader2 size={16} className="spin" aria-hidden="true" />
              <span>
                {mode === "login"
                  ? "Signing in..."
                  : mode === "register"
                    ? "Creating account..."
                    : resetStep === "request"
                      ? "Sending reset code..."
                      : "Updating password..."}
              </span>
            </span>
          ) : (
            <span key="idle" className="btn-content">
              <span>
                {mode === "login"
                  ? "Sign in"
                  : mode === "register"
                    ? "Create account"
                    : resetStep === "request"
                      ? "Send reset code"
                      : "Reset password"}
              </span>
            </span>
          )}
        </button>

        <div className="form-note">
          {mode === "login" ? (
            <>
              <Link className="text-link" href="/forgot-password">
                Forgot password?
              </Link>
              <br />
              New to THEERVU?{" "}
              <Link className="text-link" href="/register">
                Create an account
              </Link>
            </>
          ) : mode === "register" ? (
            <>
              Already registered?{" "}
              <Link className="text-link" href="/login">
                Sign in
              </Link>
            </>
          ) : (
            <>
              {resetStep === "confirm" && (
                <>
                  <button
                    type="button"
                    className="link-button"
                    onClick={() => {
                      setResetStep("request");
                      setFieldErrors({});
                      setServerError(null);
                    }}
                  >
                    Request a new code
                  </button>
                  <br />
                </>
              )}
              <Link className="text-link" href="/login">
                Return to login
              </Link>
            </>
          )}
        </div>
      </form>
    </div>
  );
}
