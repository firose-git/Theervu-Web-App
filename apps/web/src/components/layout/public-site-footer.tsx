import Link from "next/link";

export function PublicSiteFooter() {
  return (
    <footer className="site-footer">
      <div className="container">
        <div className="footer-grid">
          <div>
            <Link className="brand" href="/"><span className="brand-mark">தீ</span><span>THEERVU</span></Link>
            <p>Every problem deserves a solution. Understand your problem, organise your evidence and prepare your next step.</p>
          </div>
          <div className="footer-links">
            <div className="footer-title">Explore</div>
            <Link href="/how-it-works">How it works</Link>
            <Link href="/supported-issues">Supported issues</Link>
            <Link href="/about">About THEERVU</Link>
            <Link href="/help">Help & FAQ</Link>
          </div>
          <div className="footer-links">
            <div className="footer-title">Information</div>
            <Link href="/contact">Contact</Link>
            <Link href="/privacy">Privacy</Link>
            <Link href="/terms">Terms</Link>
            <Link href="/admin/login">Staff access</Link>
          </div>
        </div>
        <div className="footer-bottom">© {new Date().getFullYear()} THEERVU. Guidance and preparation support; outcomes are not guaranteed.</div>
      </div>
    </footer>
  );
}