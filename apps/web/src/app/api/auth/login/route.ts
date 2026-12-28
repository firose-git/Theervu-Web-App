import { NextResponse } from "next/server";
import {
  firstFieldErrors,
  loginSchema,
  setSessionCookie,
  verifyPassword,
} from "@/lib/server/auth";
import { appendAuditLog, mutateStore, readStore, sanitizeUser } from "@/lib/server/store";

export async function POST(request: Request) {
  let body: unknown;
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ error: "Invalid request payload." }, { status: 400 });
  }

  const parsed = loginSchema.safeParse(body);
  if (!parsed.success) {
    return NextResponse.json(
      { error: "Enter a valid email address and password.", fieldErrors: firstFieldErrors(parsed.error) },
      { status: 400 }
    );
  }

  const { email, password } = parsed.data;
  const store = readStore();
  const user = store.users.find((item) => item.email === email);

  if (!user || !verifyPassword(password, user.passwordHash)) {
    await mutateStore((draft) => {
      appendAuditLog(draft, {
        actorType: "system",
        actorEmail: email,
        action: "USER_LOGIN_FAILED",
        detail: "Invalid email or password attempt",
      });
    });
    return NextResponse.json(
      { error: "Incorrect email address or password." },
      { status: 401 }
    );
  }

  const caseCount = store.cases.filter((item) => item.userId === user.id).length;
  await mutateStore((draft) => {
    appendAuditLog(draft, {
      actorType: "user",
      actorEmail: user.email,
      action: "USER_LOGIN",
      detail: "Signed in to user workspace",
    });
  });

  const response = NextResponse.json({ user: sanitizeUser(user, caseCount) });
  setSessionCookie(
    response,
    "user",
    {
      sub: user.id,
      email: user.email,
      name: user.fullName,
      role: "user",
    },
    request
  );
  return response;
}
