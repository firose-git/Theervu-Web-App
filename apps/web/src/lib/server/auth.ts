import crypto from "node:crypto";
import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import { z } from "zod";

export const USER_COOKIE_NAME = "theervu_user_session";
export const ADMIN_COOKIE_NAME = "theervu_admin_session";
const SESSION_TTL_SECONDS = 60 * 60 * 24 * 7; // 7 days

export type SessionRole = "user" | "admin";

export type SessionPayload = {
  sub: string;
  email: string;
  name: string;
  role: SessionRole;
  exp: number;
};

export const emailSchema = z
  .string()
  .trim()
  .toLowerCase()
  .min(1, "Email address is required.")
  .max(254, "Email address is too long.")
  .email("Enter a valid email address.");

export const passwordSchema = z
  .string()
  .min(8, "Password must be at least 8 characters.")
  .max(128, "Password must be 128 characters or fewer.")
  .regex(/[a-z]/, "Password must include at least one lowercase letter.")
  .regex(/[A-Z]/, "Password must include at least one uppercase letter.")
  .regex(/[0-9]/, "Password must include at least one number.");

export const registerSchema = z
  .object({
    fullName: z
      .string()
      .trim()
      .min(2, "Full name must be at least 2 characters.")
      .max(100, "Full name is too long."),
    email: emailSchema,
    password: passwordSchema,
    confirmPassword: z.string().min(1, "Please confirm your password."),
  })
  .refine((data) => data.password === data.confirmPassword, {
    message: "Passwords do not match.",
    path: ["confirmPassword"],
  });

export const loginSchema = z.object({
  email: emailSchema,
  password: z.string().min(1, "Password is required."),
});

export const forgotPasswordSchema = z.object({
  email: emailSchema,
});

export const resetPasswordSchema = z
  .object({
    token: z.string().trim().min(16, "Invalid or missing reset token."),
    newPassword: passwordSchema,
    confirmPassword: z.string().min(1, "Please confirm your new password."),
  })
  .refine((data) => data.newPassword === data.confirmPassword, {
    message: "Passwords do not match.",
    path: ["confirmPassword"],
  });

export const changePasswordSchema = z
  .object({
    currentPassword: z.string().min(1, "Current password is required."),
    newPassword: passwordSchema,
    confirmPassword: z.string().min(1, "Please confirm your new password."),
  })
  .refine((data) => data.newPassword === data.confirmPassword, {
    message: "New passwords do not match.",
    path: ["confirmPassword"],
  })
  .refine((data) => data.newPassword !== data.currentPassword, {
    message: "New password must be different from your current password.",
    path: ["newPassword"],
  });

export function getSessionSecret(): string {
  const configured = process.env.SESSION_SECRET?.trim();
  if (configured && configured.length >= 16) return configured;

  if (process.env.NODE_ENV === "production") {
    throw new Error("SESSION_SECRET is not configured in environment.");
  }
  return "theervu-local-dev-ephemeral-secret-change-in-env";
}

export function getAdminEnvCredentials():
  | { configured: true; email: string; password: string }
  | { configured: false } {
  const email = process.env.ADMIN_EMAIL?.trim().toLowerCase();
  const password = process.env.ADMIN_PASSWORD;
  const sessionSecret = process.env.SESSION_SECRET?.trim();
  if (!email || !password || !sessionSecret || sessionSecret.length < 16) {
    return { configured: false };
  }
  return { configured: true, email, password };
}

function safeEqualText(a: string, b: string): boolean {
  const digestA = crypto.createHash("sha256").update(a, "utf8").digest();
  const digestB = crypto.createHash("sha256").update(b, "utf8").digest();
  return crypto.timingSafeEqual(digestA, digestB);
}

export function verifyAdminEnvCredentials(email: string, password: string):
  | { ok: true; email: string }
  | { ok: false; reason: "not_configured" | "invalid_credentials" } {
  const env = getAdminEnvCredentials();
  if (!env.configured) return { ok: false, reason: "not_configured" };
  const emailMatch = safeEqualText(email.trim().toLowerCase(), env.email);
  const passwordMatch = safeEqualText(password, env.password);
  if (emailMatch && passwordMatch) return { ok: true, email: env.email };
  return { ok: false, reason: "invalid_credentials" };
}

export function hashPassword(password: string): string {
  const salt = crypto.randomBytes(16).toString("hex");
  const derived = crypto.scryptSync(password, salt, 64).toString("hex");
  return `scrypt:${salt}:${derived}`;
}

export function verifyPassword(password: string, storedHash: string): boolean {
  const parts = storedHash.split(":");
  if (parts.length !== 3 || parts[0] !== "scrypt") return false;
  const [, salt, hashHex] = parts;
  if (!salt || !hashHex) return false;
  const derived = crypto.scryptSync(password, salt, 64);
  const expected = Buffer.from(hashHex, "hex");
  if (derived.length !== expected.length) return false;
  return crypto.timingSafeEqual(derived, expected);
}

export function generateResetToken(): { raw: string; hash: string } {
  const raw = crypto.randomBytes(24).toString("base64url");
  return { raw, hash: hashToken(raw) };
}

export function hashToken(raw: string): string {
  return crypto.createHash("sha256").update(raw, "utf8").digest("hex");
}

function signPayload(encodedPayload: string): string {
  return crypto
    .createHmac("sha256", getSessionSecret())
    .update(encodedPayload, "utf8")
    .digest("base64url");
}

export function createSessionToken(
  user: Omit<SessionPayload, "exp">,
  ttlSeconds = SESSION_TTL_SECONDS
): string {
  const payload: SessionPayload = {
    ...user,
    exp: Math.floor(Date.now() / 1000) + ttlSeconds,
  };
  const encoded = Buffer.from(JSON.stringify(payload), "utf8").toString("base64url");
  return `${encoded}.${signPayload(encoded)}`;
}

export function verifySessionToken(
  token: string | undefined,
  expectedRole: SessionRole
): SessionPayload | null {
  if (!token) return null;
  const [encoded, signature] = token.split(".");
  if (!encoded || !signature) return null;

  let expectedSig: string;
  try {
    expectedSig = signPayload(encoded);
  } catch {
    return null;
  }

  const sigBuf = Buffer.from(signature, "utf8");
  const expectedBuf = Buffer.from(expectedSig, "utf8");
  if (sigBuf.length !== expectedBuf.length) return null;
  if (!crypto.timingSafeEqual(sigBuf, expectedBuf)) return null;

  try {
    const parsed = JSON.parse(
      Buffer.from(encoded, "base64url").toString("utf8")
    ) as SessionPayload;
    if (
      !parsed ||
      parsed.role !== expectedRole ||
      typeof parsed.exp !== "number" ||
      parsed.exp <= Math.floor(Date.now() / 1000)
    ) {
      return null;
    }
    return parsed;
  } catch {
    return null;
  }
}

export async function getUserSession(): Promise<SessionPayload | null> {
  const store = await cookies();
  return verifySessionToken(store.get(USER_COOKIE_NAME)?.value, "user");
}

export async function getAdminSession(): Promise<SessionPayload | null> {
  const store = await cookies();
  return verifySessionToken(store.get(ADMIN_COOKIE_NAME)?.value, "admin");
}

function shouldUseSecureCookie(request?: Request): boolean {
  if (process.env.COOKIE_SECURE === "true") return true;
  if (process.env.COOKIE_SECURE === "false") return false;
  if (request) {
    const proto = request.headers.get("x-forwarded-proto");
    if (proto) return proto.split(",")[0].trim() === "https";
    return request.url.startsWith("https://");
  }
  return process.env.NODE_ENV === "production";
}

export function setSessionCookie(
  response: NextResponse,
  role: SessionRole,
  payload: Omit<SessionPayload, "exp">,
  request?: Request
): void {
  const name = role === "admin" ? ADMIN_COOKIE_NAME : USER_COOKIE_NAME;
  const token = createSessionToken(payload);
  response.cookies.set(name, token, {
    httpOnly: true,
    sameSite: "lax",
    path: "/",
    maxAge: SESSION_TTL_SECONDS,
    secure: shouldUseSecureCookie(request),
  });
}

export function clearSessionCookie(
  response: NextResponse,
  role: SessionRole,
  request?: Request
): void {
  const name = role === "admin" ? ADMIN_COOKIE_NAME : USER_COOKIE_NAME;
  response.cookies.set(name, "", {
    httpOnly: true,
    sameSite: "lax",
    path: "/",
    maxAge: 0,
    secure: shouldUseSecureCookie(request),
  });
}

export function firstFieldErrors(error: z.ZodError): Record<string, string> {
  const map: Record<string, string> = {};
  for (const issue of error.issues) {
    const key = issue.path[0] ? String(issue.path[0]) : "form";
    if (!map[key]) map[key] = issue.message;
  }
  return map;
}
