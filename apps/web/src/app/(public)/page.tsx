import Link from "next/link";
import {
  AlertTriangle,
  ArrowRight,
  BadgeCheck,
  FileCheck2,
  FolderOpen,
  Globe2,
  Lock,
  MessageCircle,
  PackageX,
  RotateCcw,
  ShieldCheck,
  Sparkles,
  UserCheck,
  Wrench,
} from "lucide-react";
import { ReviewCarousel } from "@/components/carousel/review-carousel";

const steps = [
  {
    icon: MessageCircle,
    title: "Tell us what happened",
    text: "Describe your issue in simple language. Start freely and save to your account when ready.",
  },
  {
    icon: FolderOpen,
    title: "Organise your evidence",
    text: "Bring together receipts, dates, screenshots, and supporting documents in one place.",
  },
  {
    icon: FileCheck2,
    title: "Prepare your next step",
    text: "Review the facts, understand possible routes, and prepare a clear request or complaint.",
  },
];

const issues = [
  {
    icon: PackageX,
    title: "Product not delivered",
    description: "Orders that are missing, delayed, or marked delivered without arrival.",
  },
  {
    icon: RotateCcw,
    title: "Refund or replacement",
    description: "Delayed refunds, return disputes, and cancellation concerns.",
  },
  {
    icon: AlertTriangle,
    title: "Defective products",
    description: "Damaged, faulty, or not-as-described products and items.",
  },
  {
    icon: Wrench,
    title: "Warranty and repairs",
    description: "After-sales service delays and unresolved warranty claims.",
  },
];

const highlights = [
  { icon: Globe2, label: "Tamil & English ready" },
  { icon: Lock, label: "Private case workspace" },
  { icon: UserCheck, label: "You control every step" },
  { icon: ShieldCheck, label: "No auto-submissions" },
];

export default function HomePage() {
  return (
    <>
      <section className="hero">
        <div className="container hero-grid">
          <div>
            <span className="eyebrow">
              <Sparkles size={13} /> Every problem deserves a solution
            </span>
            <h1>
              Understand your problem. <span>Know your next step.</span>
            </h1>
            <p className="hero-copy">
              Turn confusing consumer issues into clear, organised resolution plans. Describe what happened, gather your facts, and move forward with confidence.
            </p>
            <div className="hero-actions">
              <Link className="button" href="/app/problem/start">
                Start with my problem <ArrowRight size={17} />
              </Link>
              <Link className="button secondary" href="/how-it-works">
                See how it works
              </Link>
            </div>
            <div className="hero-note">
              <ShieldCheck size={16} /> Your information. Your decisions. No guaranteed outcomes.
            </div>
          </div>

          <div className="hero-art" aria-label="Illustration of a guided problem-solving journey">
            <div className="art-orb" />
            <div className="journey-card">
              <div className="journey-top">
                <span>YOUR PROBLEM JOURNEY</span>
                <BadgeCheck size={18} />
              </div>
              <div className="journey-title">A clearer path forward</div>
              <div className="journey-desc">
                One structured workflow that helps you organise what matters most.
              </div>
              <div className="journey-list">
                {steps.map((step, index) => (
                  <div className="journey-step" key={step.title}>
                    <span className="step-icon">
                      <step.icon size={18} />
                    </span>
                    <span className="step-text">
                      <strong>{step.title}</strong>
                      <small>Step {index + 1} · Guided by you</small>
                    </span>
                  </div>
                ))}
              </div>
            </div>
            <div className="floating-note">✓ You stay in control</div>
          </div>
        </div>

        <div className="container trust-strip" aria-label="Platform principles">
          {highlights.map((item) => (
            <div className="trust-strip-item" key={item.label}>
              <item.icon size={16} aria-hidden="true" />
              <span>{item.label}</span>
            </div>
          ))}
        </div>
      </section>

      <section className="section white">
        <div className="container">
          <div className="section-heading">
            <span className="eyebrow">Simple by design</span>
            <h2>From confusion to a clearer next step</h2>
            <p>
              You do not need to know the process before you begin. THEERVU guides you through it, one step at a time.
            </p>
          </div>
          <div className="steps-grid">
            {steps.map((step, index) => (
              <article className="info-card" key={step.title}>
                <span className="step-icon">
                  <step.icon size={21} />
                </span>
                <div className="step-kicker">STEP 0{index + 1}</div>
                <h3>{step.title}</h3>
                <p>{step.text}</p>
              </article>
            ))}
          </div>
        </div>
      </section>

      <section className="section">
        <div className="container">
          <div className="section-heading">
            <span className="eyebrow">Initial supported scope</span>
            <h2>Start with the problem you are facing</h2>
            <p>
              The first release focuses on selected Tamil Nadu consumer-service problems. Support expands only after research and validation.
            </p>
          </div>
          <div className="issue-grid">
            {issues.map((issue) => (
              <article className="issue-card" key={issue.title}>
                <span className="step-icon">
                  <issue.icon size={19} />
                </span>
                <strong>{issue.title}</strong>
                <p>{issue.description}</p>
              </article>
            ))}
          </div>
          <div className="section-action">
            <Link className="text-link" href="/supported-issues">
              See supported issues <ArrowRight size={14} />
            </Link>
          </div>
        </div>
      </section>

      <section className="section white">
        <div className="container trust-panel">
          <div>
            <span className="eyebrow">Built around trust</span>
            <h2 className="trust-heading">Your information. Your decisions.</h2>
            <p>
              THEERVU helps you prepare. It does not make official decisions, guarantee a result, or submit a complaint on your behalf.
            </p>
          </div>
          <div className="trust-list">
            <div><ShieldCheck size={19} /> You review and confirm important facts.</div>
            <div><BadgeCheck size={19} /> Guidance is tied to reviewed sources.</div>
            <div><FileCheck2 size={19} /> You decide whether and where to submit.</div>
            <div><FolderOpen size={19} /> Evidence access is designed to be private.</div>
          </div>
        </div>
      </section>

      <section className="section">
        <div className="container">
          <div className="section-heading">
            <span className="eyebrow">See it in action</span>
            <h2>How everyday issues become structured plans</h2>
            <p>
              Swipe through example scenarios to see what THEERVU helps you organise before taking action.
            </p>
          </div>
          <ReviewCarousel />
        </div>
      </section>

      <section className="section white">
        <div className="container">
          <div className="cta-panel">
            <h2>Ready to understand your next step?</h2>
            <p>
              Create your account to save cases, or explore how the guided process works first.
            </p>
            <div className="cta-actions">
              <Link className="button" href="/register">
                Create free account <ArrowRight size={17} />
              </Link>
              <Link className="button secondary" href="/app/problem/start">
                Start with my problem
              </Link>
            </div>
          </div>
        </div>
      </section>
    </>
  );
}
