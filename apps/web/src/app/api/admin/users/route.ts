import { NextResponse } from "next/server";
import { getAdminSession } from "@/lib/server/auth";
import { readStore, sanitizeUser } from "@/lib/server/store";

export async function GET() {
  const session = await getAdminSession();
  if (!session) {
    return NextResponse.json({ error: "Admin authentication required." }, { status: 401 });
  }

  const store = readStore();
  const users = store.users.map((user) => {
    const count = store.cases.filter((item) => item.userId === user.id).length;
    return sanitizeUser(user, count);
  });

  return NextResponse.json({ users });
}
