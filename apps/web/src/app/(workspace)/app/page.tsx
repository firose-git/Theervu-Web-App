import { redirect } from "next/navigation";
import { WorkspaceDashboard } from "@/components/workspace/workspace-dashboard";
import { fetchFastApiSSR } from "@/lib/server/fastapi-ssr";

export default async function WorkspaceHome() {
  const me = await fetchFastApiSSR<{ user: { full_name: string; email: string } }>("/auth/me");
  if (!me?.user) redirect("/login");

  const casesRes = await fetchFastApiSSR<{
    cases: Array<{
      id: string;
      title: string;
      category: string;
      status: string;
      updated_at: string;
    }>;
  }>("/cases");

  const cases = (casesRes?.cases ?? []).map((item) => ({
    id: item.id,
    title: item.title,
    category: item.category,
    status: item.status,
    updatedAt: item.updated_at,
  }));

  return (
    <WorkspaceDashboard
      user={{ fullName: me.user.full_name, email: me.user.email }}
      cases={cases}
    />
  );
}
