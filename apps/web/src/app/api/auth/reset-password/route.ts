import { NextResponse } from "next/server";
import {
  clearSessionCookie,
  firstFieldErrors,
  hashPassword,
  hashToken,
  resetPasswordSchema,
} from "@/lib/server/auth";
import { appendAuditLog, mutateStore } from "@/lib/server/store";

export async function POST(request: Request) {
  let body: unknown;
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ error: "Invalid request payload." }, { status: 400 });
  }

  const parsed = resetPasswordSchema.safeParse(body);
  if (!parsed.success) {
    return NextResponse.json(
      { error: "Please fix the highlighted fields.", fieldErrors: firstFieldErrors(parsed.error) },
      { status: 400 }
    );
  }

  const { token, newPassword } = parsed.data;
  const tokenHash = hashToken(token);

  const result = await mutateStore((store) => {
    const record = store.resetTokens.find((item) => item.tokenHash === tokenHash);
    if (!record || record.usedAt) {
      return { ok: false as const, error: "This reset code is invalid or has already been used." };
    }
    if (new Date(record.expiresAt).getTime() <= Date.now()) {
      record.usedAt = new Date().toISOString();
      return { ok: false as const, error: "This reset code has expired. Please request a new one." };
    }

    const user = store.users.find((item) => item.id === record.userId);
    if (!user) {
      return { ok: false as const, error: "Account not found for this reset code." };
    }

    const now = new Date().toISOString();
    user.passwordHash = hashPassword(newPassword);
    user.updatedAt = now;
    record.usedAt = now;

    appendAuditLog(store, {
      actorType: "user",
      actorEmail: user.email,
      action: "PASSWORD_RESET_COMPLETED",
      detail: "Password reset using one-time token",
    });

    return { ok: true as const };
  });

  if (!result.ok) {
    return NextResponse.json({ error: result.error }, { status: 400 });
  }

  const response = NextResponse.json({
    ok: true,
    message: "Password reset successful. You can now sign in with your new password.",
  });
  clearSessionCookie(response, "user", request);
  return response;
}
