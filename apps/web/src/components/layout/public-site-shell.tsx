import type { ReactNode } from "react";
import { PublicSiteHeader } from "./public-site-header";
import { PublicSiteFooter } from "./public-site-footer";
import { AssistantLauncher } from "../chatbot/assistant-launcher";

export function PublicSiteShell({ children }: { children: ReactNode }) {
  return <>
    <PublicSiteHeader />
    <main>{children}</main>
    <PublicSiteFooter />
    <AssistantLauncher />
  </>;
}