import crypto from "node:crypto";
import { NextResponse } from "next/server";
import { z } from "zod";
import { getAdminSession } from "@/lib/server/auth";
import { appendAuditLog, mutateStore, readStore } from "@/lib/server/store";

const addReviewSchema = z.object({
  displayName: z.string().trim().min(2).max(60),
  context: z.string().trim().min(2).max(80),
  quote: z.string().trim().min(10).max(500),
  rating: z.number().int().min(1).max(5).default(5),
});

const patchReviewSchema = z.object({
  id: z.string().trim().min(1),
  status: z.enum(["pending", "approved", "rejected"]),
});

export async function GET() {
  const session = await getAdminSession();
  if (!session) return NextResponse.json({ error: "Admin authentication required." }, { status: 401 });
  const store = readStore();
  return NextResponse.json({ settings: store.settings, reviews: store.reviews });
}

export async function POST(request: Request) {
  const session = await getAdminSession();
  if (!session) return NextResponse.json({ error: "Admin authentication required." }, { status: 401 });

  const body = await request.json().catch(() => null);
  const parsed = addReviewSchema.safeParse(body);
  if (!parsed.success) return NextResponse.json({ error: "Provide valid name, context, quote, and rating." }, { status: 400 });

  const item = await mutateStore((store) => {
    const entry = {
      id: `rev-${crypto.randomBytes(4).toString("hex")}`,
      ...parsed.data,
      status: "pending" as const,
      createdAt: new Date().toISOString(),
    };
    store.reviews.unshift(entry);
    appendAuditLog(store, { actorType: "admin", actorEmail: session.email, action: "REVIEW_ADDED", detail: `Added pending review by ${entry.displayName}` });
    return entry;
  });

  return NextResponse.json({ review: item }, { status: 201 });
}

export async function PATCH(request: Request) {
  const session = await getAdminSession();
  if (!session) return NextResponse.json({ error: "Admin authentication required." }, { status: 401 });

  const body = await request.json().catch(() => null);
  const parsed = patchReviewSchema.safeParse(body);
  if (!parsed.success) return NextResponse.json({ error: "Invalid review update." }, { status: 400 });

  const updated = await mutateStore((store) => {
    const target = store.reviews.find((r) => r.id === parsed.data.id);
    if (!target) return null;
    target.status = parsed.data.status;
    appendAuditLog(store, { actorType: "admin", actorEmail: session.email, action: "REVIEW_MODERATED", detail: `${target.displayName} -> ${target.status}` });
    return target;
  });

  if (!updated) return NextResponse.json({ error: "Review not found." }, { status: 404 });
  return NextResponse.json({ review: updated });
}
