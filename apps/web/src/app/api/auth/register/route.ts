import crypto from "node:crypto";
import { NextResponse } from "next/server";
import {
  firstFieldErrors,
  hashPassword,
  registerSchema,
  setSessionCookie,
} from "@/lib/server/auth";
import { appendAuditLog, appendNotification, mutateStore, sanitizeUser } from "@/lib/server/store";

export async function POST(request: Request) {
  let body: unknown;
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ error: "Invalid request payload." }, { status: 400 });
  }

  const parsed = registerSchema.safeParse(body);
  if (!parsed.success) {
    return NextResponse.json(
      { error: "Please fix the highlighted fields.", fieldErrors: firstFieldErrors(parsed.error) },
      { status: 400 }
    );
  }

  const { fullName, email, password } = parsed.data;
  const result = await mutateStore((store) => {
    const existing = store.users.find((user) => user.email === email);
    if (existing) {
      return { ok: false as const };
    }

    const now = new Date().toISOString();
    const user = {
      id: crypto.randomUUID(),
      fullName,
      email,
      passwordHash: hashPassword(password),
      createdAt: now,
      updatedAt: now,
    };

    store.users.unshift(user);
    appendAuditLog(store, {
      actorType: "user",
      actorEmail: email,
      action: "USER_REGISTERED",
      detail: `Created account for ${fullName}`,
    });
    appendNotification(store, {
      userId: user.id,
      kind: "security",
      title: "Welcome to THEERVU",
      message: "Your private workspace is ready. Start a new case whenever you need help organising an issue.",
      href: "/app/problem/start",
    });

    return { ok: true as const, user };
  });

  if (!result.ok) {
    return NextResponse.json(
      { error: "An account with this email address already exists." },
      { status: 409 }
    );
  }

  const response = NextResponse.json(
    { user: sanitizeUser(result.user, 0) },
    { status: 201 }
  );
  setSessionCookie(
    response,
    "user",
    {
      sub: result.user.id,
      email: result.user.email,
      name: result.user.fullName,
      role: "user",
    },
    request
  );
  return response;
}
