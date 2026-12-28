import { NextResponse } from "next/server";
import { z } from "zod";
import { getAdminEnvCredentials, getAdminSession } from "@/lib/server/auth";
import { appendAuditLog, mutateStore, readStore } from "@/lib/server/store";

const settingsSchema = z.object({
  platformName: z.string().trim().min(2).max(40),
  heroAnnouncement: z.string().trim().min(3).max(160),
  defaultLanguage: z.enum(["en", "ta"]),
  maintenanceNotice: z.string().trim().max(240),
});

export async function GET() {
  const session = await getAdminSession();
  if (!session) return NextResponse.json({ error: "Admin authentication required." }, { status: 401 });

  const envCheck = getAdminEnvCredentials();
  return NextResponse.json({
    settings: readStore().settings,
    security: {
      adminEnvConfigured: envCheck.configured,
      sessionSecretConfigured: Boolean(process.env.SESSION_SECRET?.trim()),
      cookieMode: "HttpOnly · SameSite=Lax · HMAC-SHA256",
      passwordHashing: "scrypt + random 16-byte salt",
    },
  });
}

export async function PATCH(request: Request) {
  const session = await getAdminSession();
  if (!session) return NextResponse.json({ error: "Admin authentication required." }, { status: 401 });

  const body = await request.json().catch(() => null);
  const parsed = settingsSchema.safeParse(body);
  if (!parsed.success) return NextResponse.json({ error: "Invalid settings values." }, { status: 400 });

  const updated = await mutateStore((store) => {
    store.settings = {
      ...parsed.data,
      updatedAt: new Date().toISOString(),
    };
    appendAuditLog(store, { actorType: "admin", actorEmail: session.email, action: "SETTINGS_UPDATED", detail: `Language=${parsed.data.defaultLanguage}` });
    return store.settings;
  });

  return NextResponse.json({ settings: updated });
}
