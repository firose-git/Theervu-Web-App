import { NextResponse } from "next/server";
import { getAdminSession } from "@/lib/server/auth";
import { readStore } from "@/lib/server/store";

export async function GET() {
  const session = await getAdminSession();
  if (!session) {
    return NextResponse.json({ error: "Admin authentication required." }, { status: 401 });
  }

  const store = readStore();
  const openCases = store.cases.filter((item) => item.status !== "resolved").length;
  const resolvedCases = store.cases.filter((item) => item.status === "resolved").length;

  return NextResponse.json({
    metrics: {
      totalUsers: store.users.length,
      totalCases: store.cases.length,
      openCases,
      resolvedCases,
      auditCount: store.auditLogs.length,
    },
    recentCases: store.cases.slice(0, 6),
    recentAuditLogs: store.auditLogs.slice(0, 8),
  });
}
