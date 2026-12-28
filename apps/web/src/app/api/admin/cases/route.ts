import { NextResponse } from "next/server";
import { z } from "zod";
import { getAdminSession } from "@/lib/server/auth";
import { appendAuditLog, appendNotification, mutateStore, readStore } from "@/lib/server/store";

const updateCaseSchema = z.object({
  caseId: z.string().trim().min(1),
  status: z.enum([
    "draft",
    "submitted",
    "in_review",
    "needs_info",
    "guidance_ready",
    "prepared",
    "resolved",
    "closed",
  ]),
});

export async function GET() {
  const session = await getAdminSession();
  if (!session) {
    return NextResponse.json({ error: "Admin authentication required." }, { status: 401 });
  }

  const store = readStore();
  return NextResponse.json({ cases: store.cases });
}

export async function PATCH(request: Request) {
  const session = await getAdminSession();
  if (!session) {
    return NextResponse.json({ error: "Admin authentication required." }, { status: 401 });
  }

  let body: unknown;
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ error: "Invalid request payload." }, { status: 400 });
  }

  const parsed = updateCaseSchema.safeParse(body);
  if (!parsed.success) {
    return NextResponse.json({ error: "Invalid case status update." }, { status: 400 });
  }

  const result = await mutateStore((store) => {
    const record = store.cases.find((item) => item.id === parsed.data.caseId);
    if (!record) return null;
    const previous = record.status;
    record.status = parsed.data.status;
    record.updatedAt = new Date().toISOString();
    appendAuditLog(store, {
      actorType: "admin",
      actorEmail: session.email,
      action: "CASE_STATUS_UPDATED",
      detail: `${record.id}: ${previous} -> ${record.status}`,
    });
    appendNotification(store, {
      userId: record.userId,
      kind: "case",
      title: "Case status updated",
      message: `${record.id} status changed to ${record.status.replace("_", " ")}.`,
      href: `/app/cases/${record.id}`,
    });
    return record;
  });

  if (!result) {
    return NextResponse.json({ error: "Case not found." }, { status: 404 });
  }

  return NextResponse.json({ case: result });
}
