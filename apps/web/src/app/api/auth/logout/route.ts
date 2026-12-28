import { NextResponse } from "next/server";
import { clearSessionCookie, getUserSession } from "@/lib/server/auth";
import { appendAuditLog, mutateStore } from "@/lib/server/store";

export async function POST(request: Request) {
  const session = await getUserSession();
  if (session) {
    await mutateStore((store) => {
      appendAuditLog(store, {
        actorType: "user",
        actorEmail: session.email,
        action: "USER_LOGOUT",
        detail: "Signed out of user workspace",
      });
    });
  }

  const response = NextResponse.json({ ok: true });
  clearSessionCookie(response, "user", request);
  return response;
}
