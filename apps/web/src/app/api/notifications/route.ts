import { NextResponse } from "next/server";
import { getUserSession } from "@/lib/server/auth";
import { mutateStore, readStore } from "@/lib/server/store";

export async function GET() {
  const session = await getUserSession();
  if (!session) return NextResponse.json({ error: "Not authenticated." }, { status: 401 });

  const notifications = readStore().notifications.filter((n) => n.userId === session.sub);
  return NextResponse.json({
    notifications,
    unreadCount: notifications.filter((n) => !n.read).length,
  });
}

export async function PATCH(request: Request) {
  const session = await getUserSession();
  if (!session) return NextResponse.json({ error: "Not authenticated." }, { status: 401 });

  const body = (await request.json().catch(() => ({}))) as { id?: string; markAll?: boolean };
  const updated = await mutateStore((store) => {
    let count = 0;
    for (const item of store.notifications) {
      if (item.userId !== session.sub) continue;
      if (body.markAll || item.id === body.id) {
        if (!item.read) {
          item.read = true;
          count += 1;
        }
      }
    }
    return count;
  });

  return NextResponse.json({ ok: true, marked: updated });
}
