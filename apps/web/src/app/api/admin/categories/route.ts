import crypto from "node:crypto";
import { NextResponse } from "next/server";
import { z } from "zod";
import { getAdminSession } from "@/lib/server/auth";
import { appendAuditLog, mutateStore, readStore } from "@/lib/server/store";

const createSchema = z.object({
  name: z.string().trim().min(2).max(80),
  description: z.string().trim().min(4).max(240),
});

const patchSchema = z.object({
  id: z.string().trim().min(1),
  active: z.boolean(),
});

export async function GET() {
  const session = await getAdminSession();
  if (!session) return NextResponse.json({ error: "Admin authentication required." }, { status: 401 });
  const store = readStore();
  return NextResponse.json({ categories: store.categories });
}

export async function POST(request: Request) {
  const session = await getAdminSession();
  if (!session) return NextResponse.json({ error: "Admin authentication required." }, { status: 401 });

  const body = await request.json().catch(() => null);
  const parsed = createSchema.safeParse(body);
  if (!parsed.success) return NextResponse.json({ error: "Provide a valid category name and description." }, { status: 400 });

  const item = await mutateStore((store) => {
    const entry = {
      id: `cat-${crypto.randomBytes(4).toString("hex")}`,
      name: parsed.data.name,
      description: parsed.data.description,
      active: true,
      updatedAt: new Date().toISOString(),
    };
    store.categories.unshift(entry);
    appendAuditLog(store, { actorType: "admin", actorEmail: session.email, action: "CATEGORY_ADDED", detail: entry.name });
    return entry;
  });

  return NextResponse.json({ category: item }, { status: 201 });
}

export async function PATCH(request: Request) {
  const session = await getAdminSession();
  if (!session) return NextResponse.json({ error: "Admin authentication required." }, { status: 401 });

  const body = await request.json().catch(() => null);
  const parsed = patchSchema.safeParse(body);
  if (!parsed.success) return NextResponse.json({ error: "Invalid update payload." }, { status: 400 });

  const updated = await mutateStore((store) => {
    const target = store.categories.find((c) => c.id === parsed.data.id);
    if (!target) return null;
    target.active = parsed.data.active;
    target.updatedAt = new Date().toISOString();
    appendAuditLog(store, {
      actorType: "admin",
      actorEmail: session.email,
      action: "CATEGORY_UPDATED",
      detail: `${target.name} -> ${target.active ? "active" : "paused"}`,
    });
    return target;
  });

  if (!updated) return NextResponse.json({ error: "Category not found." }, { status: 404 });
  return NextResponse.json({ category: updated });
}

export async function DELETE(request: Request) {
  const session = await getAdminSession();
  if (!session) return NextResponse.json({ error: "Admin authentication required." }, { status: 401 });

  const id = new URL(request.url).searchParams.get("id");
  if (!id) return NextResponse.json({ error: "Missing category id." }, { status: 400 });

  const removed = await mutateStore((store) => {
    const idx = store.categories.findIndex((c) => c.id === id);
    if (idx === -1) return null;
    const [item] = store.categories.splice(idx, 1);
    appendAuditLog(store, { actorType: "admin", actorEmail: session.email, action: "CATEGORY_DELETED", detail: item.name });
    return item;
  });

  if (!removed) return NextResponse.json({ error: "Category not found." }, { status: 404 });
  return NextResponse.json({ ok: true });
}
