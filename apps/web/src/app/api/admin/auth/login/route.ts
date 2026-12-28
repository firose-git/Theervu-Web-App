import { NextResponse } from "next/server";
import {
  firstFieldErrors,
  loginSchema,
  setSessionCookie,
  verifyAdminEnvCredentials,
} from "@/lib/server/auth";
import { appendAuditLog, mutateStore } from "@/lib/server/store";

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
      { error: "Enter a valid staff email and password.", fieldErrors: firstFieldErrors(parsed.error) },
      { status: 400 }
    );
  }

  const check = verifyAdminEnvCredentials(parsed.data.email, parsed.data.password);
  if (!check.ok) {
    if (check.reason === "not_configured") {
      return NextResponse.json(
        {
          error:
            "Admin access is not configured. Set ADMIN_EMAIL, ADMIN_PASSWORD, and SESSION_SECRET in .env.local.",
        },
        { status: 503 }
      );
    }

    await mutateStore((store) => {
      appendAuditLog(store, {
        actorType: "system",
        actorEmail: parsed.data.email,
        action: "ADMIN_LOGIN_FAILED",
        detail: "Rejected admin sign-in attempt",
      });
    });

    return NextResponse.json(
      { error: "Incorrect administrator email or password." },
      { status: 401 }
    );
  }

  await mutateStore((store) => {
    appendAuditLog(store, {
      actorType: "admin",
      actorEmail: check.email,
      action: "ADMIN_LOGIN",
      detail: "Signed in to restricted admin workspace",
    });
  });

  const response = NextResponse.json({
    admin: { email: check.email, name: "Administrator", role: "admin" },
  });
  setSessionCookie(
    response,
    "admin",
    {
      sub: "env-admin",
      email: check.email,
      name: "Administrator",
      role: "admin",
    },
    request
  );
  return response;
}
