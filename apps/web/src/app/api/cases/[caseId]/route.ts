import { NextResponse } from "next/server";
import { z } from "zod";
import { getUserSession } from "@/lib/server/auth";
import { appendAuditLog, appendNotification, mutateStore, readStore } from "@/lib/server/store";

const patchCaseSchema = z.object({
  status: z.enum(["draft", "submitted", "prepared", "resolved"]),
});

export async function GET(
  _request: Request,
  context: { params: Promise<{ caseId: string }> }
) {
  const session = await getUserSession();
  if (!session) {
    return NextResponse.json({ error: "Not authenticated." }, { status: 401 });
  }

  const { caseId } = await context.params;
  const store = readStore();
  const item = store.cases.find((entry) => entry.id === caseId);
  if (!item || item.userId !== session.sub) {
    return NextResponse.json({ error: "Case not found." }, { status: 404 });
  }

  return NextResponse.json({ case: item });
}

export async function PATCH(
  request: Request,
  context: { params: Promise<{ caseId: string }> }
) {
  const session = await getUserSession();
  if (!session) return NextResponse.json({ error: "Not authenticated." }, { status: 401 });

  const body = await request.json().catch(() => null);
  const parsed = patchCaseSchema.safeParse(body);
  if (!parsed.success) return NextResponse.json({ error: "Invalid status." }, { status: 400 });

  const { caseId } = await context.params;
  const updated = await mutateStore((store) => {
    const item = store.cases.find((entry) => entry.id === caseId && entry.userId === session.sub);
    if (!item) return null;
    item.status = parsed.data.status;
    item.updatedAt = new Date().toISOString();
    appendAuditLog(store, {
      actorType: "user",
      actorEmail: session.email,
      action: "CASE_STATUS_CHANGED_BY_USER",
      detail: `${item.id} -> ${item.status}`,
    });
    appendNotification(store, {
      userId: session.sub,
      kind: "case",
      title: "Case status updated",
      message: `${item.id} was marked as ${item.status.replace("_", " ")}.`,
      href: `/app/cases/${item.id}`,
    });
    return item;
  });

  if (!updated) return NextResponse.json({ error: "Case not found." }, { status: 404 });
  return NextResponse.json({ case: updated });
}
