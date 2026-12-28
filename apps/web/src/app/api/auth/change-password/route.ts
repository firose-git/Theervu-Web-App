import { NextResponse } from "next/server";
import {
  changePasswordSchema,
  firstFieldErrors,
  getUserSession,
  hashPassword,
  verifyPassword,
} from "@/lib/server/auth";
import { appendAuditLog, appendNotification, mutateStore } from "@/lib/server/store";

export async function POST(request: Request) {
  const session = await getUserSession();
  if (!session) {
    return NextResponse.json({ error: "Please sign in first." }, { status: 401 });
  }

  let body: unknown;
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ error: "Invalid request payload." }, { status: 400 });
  }

  const parsed = changePasswordSchema.safeParse(body);
  if (!parsed.success) {
    return NextResponse.json(
      { error: "Please fix the highlighted fields.", fieldErrors: firstFieldErrors(parsed.error) },
      { status: 400 }
    );
  }

  const { currentPassword, newPassword } = parsed.data;
  const result = await mutateStore((store) => {
    const user = store.users.find((item) => item.id === session.sub);
    if (!user) return { ok: false as const, status: 404, error: "Account not found." };
    if (!verifyPassword(currentPassword, user.passwordHash)) {
      appendAuditLog(store, {
        actorType: "user",
        actorEmail: user.email,
        action: "PASSWORD_CHANGE_FAILED",
        detail: "Incorrect current password provided",
      });
      return { ok: false as const, status: 401, error: "Current password is incorrect." };
    }

    user.passwordHash = hashPassword(newPassword);
    user.updatedAt = new Date().toISOString();
    appendAuditLog(store, {
      actorType: "user",
      actorEmail: user.email,
      action: "PASSWORD_CHANGED",
      detail: "Password updated from workspace settings",
    });
    appendNotification(store, {
      userId: user.id,
      kind: "security",
      title: "Password updated",
      message: "Your account password was changed successfully.",
      href: "/app/account",
    });
    return { ok: true as const };
  });

  if (!result.ok) {
    return NextResponse.json({ error: result.error }, { status: result.status });
  }

  return NextResponse.json({ ok: true, message: "Your password has been updated." });
}
