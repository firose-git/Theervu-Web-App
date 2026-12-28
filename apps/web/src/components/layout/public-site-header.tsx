import Link from "next/link";
import { LanguageSwitcher } from "@/components/navigation/language-switcher";

export function PublicSiteHeader() {
  return (
    <header className="site-header">
      <div className="container header-inner">
        <Link className="brand notranslate" translate="no" href="/" aria-label="THEERVU home">
          <span className="brand-mark">தீ</span><span>THEERVU</span>
        </Link>
        <nav className="nav-links" aria-label="Main navigation">
          <Link href="/how-it-works">How it works</Link>
          <Link href="/supported-issues">Supported issues</Link>
          <Link href="/about">About</Link>
          <Link href="/help">Help</Link>
        </nav>
        <div className="nav-actions">
          <LanguageSwitcher variant="compact" />
          <Link className="text-link" href="/login">Log in</Link>
          <Link className="button small" href="/register">Get started</Link>
        </div>
      </div>
    </header>
  );
}