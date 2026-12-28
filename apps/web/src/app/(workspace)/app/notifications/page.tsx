import { redirect } from "next/navigation";
import { NotificationsPanel } from "@/components/workspace/notifications-panel";
import { fetchFastApiSSR } from "@/lib/server/fastapi-ssr";

export default async function NotificationsPage() {
  const me = await fetchFastApiSSR<{ user: { id: string } }>("/auth/me");
  if (!me?.user) redirect("/login");

  const data = await fetchFastApiSSR<{
    notifications: Array<{
      id: string;
      kind: "case" | "document" | "security";
      title: string;
      message: string;
      href?: string;
      read: boolean;
      created_at: string;
    }>;
  }>("/notifications");

  const items = (data?.notifications ?? []).map((n) => ({
    id: n.id,
    userId: me.user.id,
    kind: n.kind,
    title: n.title,
    message: n.message,
    href: n.href,
    read: n.read,
    createdAt: n.created_at,
  }));
  return <NotificationsPanel initialItems={items} />;
}
