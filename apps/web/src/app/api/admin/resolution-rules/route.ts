import crypto from "node:crypto";
import { NextResponse } from "next/server";
import { z } from "zod";
import { getAdminSession } from "@/lib/server/auth";
import { appendAuditLog, mutateStore, readStore } from "@/lib/server/store";

const createSchema = z.object({
  title: z.string().trim().min(3).max(160),
  category: z.string().trim().min(2).max(80),
  version: z.string().trim().min(1).max(20),
  status: z.enum(["active", "review", "draft"]).default("draft"),
});

const patchSchema = z.object({
  id: z.string().trim().min(1),
  status: z.enum(["active", "review", "draft"]),
});

export async function GET() {
  const session = await getAdminSession();
  if (!session) return NextResponse.json({ error: "Admin authentication required." }, { status: 401 });
  return NextResponse.json({ resolutionRules: readStore().resolutionRules });
}

export async function POST(request: Request) {
  const session = await getAdminSession();
  if (!session) return NextResponse.json({ error: "Admin authentication required." }, { status: 401 });

  const body = await request.json().catch(() => null);
  const parsed = createSchema.safeParse(body);
  if (!parsed.success) return NextResponse.json({ error: "Provide valid rule title, category, and version." }, { status: 400 });

  const item = await mutateStore((store) => {
    const entry = {
      id: `rule-${crypto.randomBytes(4).toString("hex")}`,
      ...parsed.data,
      updatedAt: new Date().toISOString(),
    };
    store.resolutionRules.unshift(entry);
    appendAuditLog(store, { actorType: "admin", actorEmail: session.email, action: "RULE_ADDED", detail: `${entry.title} (${entry.version})` });
    return entry;
  });

  return NextResponse.json({ resolutionRule: item }, { status: 201 });
}

export async function PATCH(request: Request) {
  const session = await getAdminSession();
  if (!session) return NextResponse.json({ error: "Admin authentication required." }, { status: 401 });

  const body = await request.json().catch(() => null);
  const parsed = patchSchema.safeParse(body);
  if (!parsed.success) return NextResponse.json({ error: "Invalid rule status." }, { status: 400 });

  const updated = await mutateStore((store) => {
    const target = store.resolutionRules.find((r) => r.id === parsed.data.id);
    if (!target) return null;
    target.status = parsed.data.status;
    target.updatedAt = new Date().toISOString();
    appendAuditLog(store, { actorType: "admin", actorEmail: session.email, action: "RULE_UPDATED", detail: `${target.title} -> ${target.status}` });
    return target;
  });

  if (!updated) return NextResponse.json({ error: "Resolution rule not found." }, { status: 404 });
  return NextResponse.json({ resolutionRule: updated });
}

export async function DELETE(request: Request) {
  const session = await getAdminSession();
  if (!session) return NextResponse.json({ error: "Admin authentication required." }, { status: 401 });

  const id = new URL(request.url).searchParams.get("id");
  if (!id) return NextResponse.json({ error: "Missing rule id." }, { status: 400 });

  const removed = await mutateStore((store) => {
    const idx = store.resolutionRules.findIndex((r) => r.id === id);
    if (idx === -1) return null;
    const [item] = store.resolutionRules.splice(idx, 1);
    appendAuditLog(store, { actorType: "admin", actorEmail: session.email, action: "RULE_DELETED", detail: item.title });
    return item;
  });

  if (!removed) return NextResponse.json({ error: "Resolution rule not found." }, { status: 404 });
  return NextResponse.json({ ok: true });
}
