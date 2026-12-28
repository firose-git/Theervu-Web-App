import { NextResponse } from "next/server";
import { getAdminSession } from "@/lib/server/auth";
import { readStore } from "@/lib/server/store";

export async function GET() {
  const session = await getAdminSession();
  if (!session) {
    return NextResponse.json({ error: "Admin authentication required." }, { status: 401 });
  }

  const store = readStore();
  return NextResponse.json({ auditLogs: store.auditLogs });
}
