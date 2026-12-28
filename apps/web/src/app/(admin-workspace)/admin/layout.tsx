import type { ReactNode } from "react";
import { redirect } from "next/navigation";
import { AdminShell } from "@/components/layout/admin-shell";
import { fetchFastApiSSR } from "@/lib/server/fastapi-ssr";

export default async function AdminLayout({ children }: { children: ReactNode }) {
  const me = await fetchFastApiSSR<{ admin: { email: string; name: string; role: string } }>(
    "/admin/auth/me"
  );
  if (!me?.admin) {
    redirect("/admin/login");
  }

  return <AdminShell adminEmail={me.admin.email}>{children}</AdminShell>;
}
