import Link from "next/link";

export function FeaturePage({ title, description, bullets = [] }: { title: string; description: string; bullets?: string[] }) {
  return <div className="container">
    <section className="page-hero"><span className="eyebrow">THEERVU</span><h1>{title}</h1><p>{description}</p></section>
    <section className="content-card">
      {bullets.length > 0 ? <ul style={{lineHeight:2.1,color:"var(--muted)"}}>{bullets.map((item) => <li key={item}>{item}</li>)}</ul> : <p className="muted">Detailed content for this section will be added against the approved product requirements and verified information.</p>}
      <Link className="button" href="/app/problem/start">Start with my problem</Link>
    </section>
  </div>;
}