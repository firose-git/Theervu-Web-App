import { redirect } from "next/navigation";
import { AccountPanel } from "@/components/workspace/account-panel";
import { fetchFastApiSSR } from "@/lib/server/fastapi-ssr";

export default async function AccountPage() {
  const me = await fetchFastApiSSR<{
    user: { full_name: string; email: string; created_at: string };
  }>("/auth/me");
  if (!me?.user) redirect("/login");

  return (
    <AccountPanel
      user={{
        fullName: me.user.full_name,
        email: me.user.email,
        createdAt: me.user.created_at,
      }}
    />
  );
}
