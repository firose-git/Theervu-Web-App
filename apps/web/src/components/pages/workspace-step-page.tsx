import Link from "next/link";

export function WorkspaceStepPage({ title, description, nextHref = "/app" }: { title: string; description: string; nextHref?: string }) {
  return <><span className="eyebrow">GUIDED PROBLEM JOURNEY</span><h1 style={{fontSize:38,letterSpacing:"-.04em"}}>{title}</h1><p className="muted" style={{maxWidth:700,lineHeight:1.7}}>{description}</p><div className="content-card"><p className="muted">This screen is the frontend structure only. Form validation, saving, uploads and case processing will be connected to the approved API contracts in the integration step.</p><Link className="button" href={nextHref}>Continue</Link></div></>;
}