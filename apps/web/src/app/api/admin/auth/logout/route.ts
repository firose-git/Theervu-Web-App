import { NextResponse } from "next/server";
import { clearSessionCookie, getAdminSession } from "@/lib/server/auth";
import { appendAuditLog, mutateStore } from "@/lib/server/store";

export async function POST(request: Request) {
  const session = await getAdminSession();
  if (session) {
    await mutateStore((store) => {
      appendAuditLog(store, {
        actorType: "admin",
        actorEmail: session.email,
        action: "ADMIN_LOGOUT",
        detail: "Signed out of admin workspace",
      });
    });
  }

  const response = NextResponse.json({ ok: true });
  clearSessionCookie(response, "admin", request);
  return response;
}
