import { NextResponse } from "next/server";
import { getAdminSession } from "@/lib/server/auth";

export async function GET() {
  const session = await getAdminSession();
  if (!session) {
    return NextResponse.json({ error: "Admin authentication required." }, { status: 401 });
  }
  return NextResponse.json({
    admin: { email: session.email, name: session.name, role: session.role },
  });
}
