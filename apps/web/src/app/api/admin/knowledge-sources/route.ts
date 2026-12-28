import crypto from "node:crypto";
import { NextResponse } from "next/server";
import { z } from "zod";
import { getAdminSession } from "@/lib/server/auth";
import { appendAuditLog, mutateStore, readStore } from "@/lib/server/store";

const createSchema = z.object({
  title: z.string().trim().min(3).max(160),
  jurisdiction: z.string().trim().min(2).max(80),
  sourceUrl: z.string().trim().url("Enter a valid https:// or http:// URL."),
  status: z.enum(["verified", "pending_review", "draft"]).default("pending_review"),
});

const patchSchema = z.object({
  id: z.string().trim().min(1),
  status: z.enum(["verified", "pending_review", "draft"]),
});

export async function GET() {
  const session = await getAdminSession();
  if (!session) return NextResponse.json({ error: "Admin authentication required." }, { status: 401 });
  return NextResponse.json({ knowledgeSources: readStore().knowledgeSources });
}

export async function POST(request: Request) {
  const session = await getAdminSession();
  if (!session) return NextResponse.json({ error: "Admin authentication required." }, { status: 401 });

  const body = await request.json().catch(() => null);
  const parsed = createSchema.safeParse(body);
  if (!parsed.success) return NextResponse.json({ error: "Check title, jurisdiction, and valid URL." }, { status: 400 });

  const item = await mutateStore((store) => {
    const entry = {
      id: `src-${crypto.randomBytes(4).toString("hex")}`,
      ...parsed.data,
      updatedAt: new Date().toISOString(),
    };
    store.knowledgeSources.unshift(entry);
    appendAuditLog(store, { actorType: "admin", actorEmail: session.email, action: "KNOWLEDGE_SOURCE_ADDED", detail: entry.title });
    return entry;
  });

  return NextResponse.json({ knowledgeSource: item }, { status: 201 });
}

export async function PATCH(request: Request) {
  const session = await getAdminSession();
  if (!session) return NextResponse.json({ error: "Admin authentication required." }, { status: 401 });

  const body = await request.json().catch(() => null);
  const parsed = patchSchema.safeParse(body);
  if (!parsed.success) return NextResponse.json({ error: "Invalid source status." }, { status: 400 });

  const updated = await mutateStore((store) => {
    const target = store.knowledgeSources.find((s) => s.id === parsed.data.id);
    if (!target) return null;
    target.status = parsed.data.status;
    target.updatedAt = new Date().toISOString();
    appendAuditLog(store, { actorType: "admin", actorEmail: session.email, action: "KNOWLEDGE_SOURCE_UPDATED", detail: `${target.title} -> ${target.status}` });
    return target;
  });

  if (!updated) return NextResponse.json({ error: "Knowledge source not found." }, { status: 404 });
  return NextResponse.json({ knowledgeSource: updated });
}

export async function DELETE(request: Request) {
  const session = await getAdminSession();
  if (!session) return NextResponse.json({ error: "Admin authentication required." }, { status: 401 });

  const id = new URL(request.url).searchParams.get("id");
  if (!id) return NextResponse.json({ error: "Missing source id." }, { status: 400 });

  const removed = await mutateStore((store) => {
    const idx = store.knowledgeSources.findIndex((s) => s.id === id);
    if (idx === -1) return null;
    const [item] = store.knowledgeSources.splice(idx, 1);
    appendAuditLog(store, { actorType: "admin", actorEmail: session.email, action: "KNOWLEDGE_SOURCE_DELETED", detail: item.title });
    return item;
  });

  if (!removed) return NextResponse.json({ error: "Knowledge source not found." }, { status: 404 });
  return NextResponse.json({ ok: true });
}
