import { NextResponse } from "next/server";
import {
  firstFieldErrors,
  forgotPasswordSchema,
  generateResetToken,
} from "@/lib/server/auth";
import { appendAuditLog, mutateStore } from "@/lib/server/store";

const RESET_TTL_MS = 15 * 60 * 1000; // 15 minutes

export async function POST(request: Request) {
  let body: unknown;
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ error: "Invalid request payload." }, { status: 400 });
  }

  const parsed = forgotPasswordSchema.safeParse(body);
  if (!parsed.success) {
    return NextResponse.json(
      { error: "Enter a valid email address.", fieldErrors: firstFieldErrors(parsed.error) },
      { status: 400 }
    );
  }

  const { email } = parsed.data;
  const issued = await mutateStore((store) => {
    const user = store.users.find((item) => item.email === email);
    if (!user) return null;

    const now = Date.now();
    // Invalidate previous unused tokens for this user.
    for (const existing of store.resetTokens) {
      if (existing.userId === user.id && !existing.usedAt) {
        existing.usedAt = new Date(now).toISOString();
      }
    }

    const { raw, hash } = generateResetToken();
    store.resetTokens.unshift({
      tokenHash: hash,
      userId: user.id,
      email: user.email,
      expiresAt: new Date(now + RESET_TTL_MS).toISOString(),
      usedAt: null,
      createdAt: new Date(now).toISOString(),
    });

    if (store.resetTokens.length > 200) {
      store.resetTokens.length = 200;
    }

    appendAuditLog(store, {
      actorType: "system",
      actorEmail: user.email,
      action: "PASSWORD_RESET_REQUESTED",
      detail: "Issued 15-minute one-time reset token",
    });

    return raw;
  });

  const isLocalPreview =
    request.url.startsWith("http://localhost") ||
    request.url.startsWith("http://127.0.0.1") ||
    process.env.NODE_ENV !== "production";

  return NextResponse.json({
    ok: true,
    message:
      "If an account exists for that email address, a password reset code has been prepared (valid for 15 minutes).",
    ...(isLocalPreview && issued
      ? {
          devMode: true,
          devResetToken: issued,
          devNotice:
            "Local development preview: email/SMTP delivery is not configured yet, so the one-time reset code is shown here for testing.",
        }
      : {}),
  });
}
