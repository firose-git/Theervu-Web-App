import type { ReactNode } from "react";
import Link from "next/link";
import { AssistantLauncher } from "@/components/chatbot/assistant-launcher";
import { LanguageSwitcher } from "@/components/navigation/language-switcher";

export default function AuthLayout({ children }: { children: ReactNode }) {
  return (
    <>
      <header className="site-header">
        <div className="container header-inner">
          <Link className="brand notranslate" translate="no" href="/">
            <span className="brand-mark">தீ</span>THEERVU
          </Link>
          <div className="nav-actions">
            <LanguageSwitcher variant="compact" />
            <Link className="text-link" href="/">Back to website</Link>
          </div>
        </div>
      </header>
      <main>{children}</main>
      <AssistantLauncher />
    </>
  );
}