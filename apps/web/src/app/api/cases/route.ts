import { NextResponse } from "next/server";
import { z } from "zod";
import { firstFieldErrors, getUserSession } from "@/lib/server/auth";
import {
  appendAuditLog,
  appendNotification,
  generateCaseId,
  mutateStore,
  readStore,
} from "@/lib/server/store";

const createCaseSchema = z.object({
  title: z.string().trim().min(4, "Give your problem a short title (at least 4 characters).").max(120),
  category: z.string().trim().min(2, "Select a problem category.").max(60),
  description: z.string().trim().min(15, "Describe what happened in at least 15 characters.").max(3000),
  incidentDate: z.string().trim().max(30).optional().default(""),
  amount: z.string().trim().max(40).optional().default(""),
  expectedOutcome: z.string().trim().max(400).optional().default(""),
  status: z.enum(["draft", "submitted"]).optional().default("submitted"),
});

export async function GET() {
  const session = await getUserSession();
  if (!session) {
    return NextResponse.json({ error: "Please sign in to view your cases." }, { status: 401 });
  }

  const store = readStore();
  const cases = store.cases.filter((item) => item.userId === session.sub);
  return NextResponse.json({ cases });
}

export async function POST(request: Request) {
  const session = await getUserSession();
  if (!session) {
    return NextResponse.json({ error: "Please sign in to save a case." }, { status: 401 });
  }

  let body: unknown;
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ error: "Invalid request payload." }, { status: 400 });
  }

  const parsed = createCaseSchema.safeParse(body);
  if (!parsed.success) {
    return NextResponse.json(
      { error: "Please check the problem details.", fieldErrors: firstFieldErrors(parsed.error) },
      { status: 400 }
    );
  }

  const newCase = await mutateStore((store) => {
    const now = new Date().toISOString();
    const record = {
      id: generateCaseId(),
      userId: session.sub,
      userName: session.name,
      userEmail: session.email,
      title: parsed.data.title,
      category: parsed.data.category,
      description: parsed.data.description,
      incidentDate: parsed.data.incidentDate,
      amount: parsed.data.amount,
      expectedOutcome: parsed.data.expectedOutcome,
      status: parsed.data.status,
      createdAt: now,
      updatedAt: now,
    };
    store.cases.unshift(record);
    appendAuditLog(store, {
      actorType: "user",
      actorEmail: session.email,
      action: parsed.data.status === "draft" ? "CASE_DRAFT_SAVED" : "CASE_CREATED",
      detail: `${record.id} (${record.category})`,
    });
    appendNotification(store, {
      userId: session.sub,
      kind: "case",
      title: parsed.data.status === "draft" ? "Draft case saved" : "New case saved",
      message: `${record.id} — "${record.title}" is now in your workspace.`,
      href: `/app/cases/${record.id}`,
    });
    return record;
  });

  return NextResponse.json({ case: newCase }, { status: 201 });
}
