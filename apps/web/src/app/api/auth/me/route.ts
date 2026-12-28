import { NextResponse } from "next/server";
import { getUserSession } from "@/lib/server/auth";
import { readStore, sanitizeUser } from "@/lib/server/store";

export async function GET() {
  const session = await getUserSession();
  if (!session) {
    return NextResponse.json({ error: "Not authenticated." }, { status: 401 });
  }

  const store = readStore();
  const user = store.users.find((item) => item.id === session.sub);
  if (!user) {
    return NextResponse.json({ error: "Account not found." }, { status: 401 });
  }

  const caseCount = store.cases.filter((item) => item.userId === user.id).length;
  return NextResponse.json({ user: sanitizeUser(user, caseCount) });
}
