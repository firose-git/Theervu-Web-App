import type { ReactNode } from "react";
import { redirect } from "next/navigation";
import { UserWorkspaceShell } from "@/components/layout/user-workspace-shell";
import { fetchFastApiSSR } from "@/lib/server/fastapi-ssr";

export default async function WorkspaceLayout({ children }: { children: ReactNode }) {
  const me = await fetchFastApiSSR<{ user: { full_name: string; email: string } }>("/auth/me");
  if (!me?.user) {
    redirect("/login");
  }

  const notifData = await fetchFastApiSSR<{ unread_count: number }>("/notifications");
  const unreadCount = notifData?.unread_count ?? 0;

  return (
    <UserWorkspaceShell
      userName={me.user.full_name}
      userEmail={me.user.email}
      unreadCount={unreadCount}
    >
      {children}
    </UserWorkspaceShell>
  );
}
