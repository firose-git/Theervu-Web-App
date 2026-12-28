"use client";

import { useCallback, useEffect, useState } from "react";
import {
  ChevronLeft,
  ChevronRight,
  FileCheck2,
  FolderOpen,
  PackageX,
  Pause,
  Play,
  RotateCcw,
  Wrench,
} from "lucide-react";

type Review = { quote: string; displayName: string; context: string; rating?: number };

type PreviewSlide = {
  id: string;
  tag: string;
  title: string;
  summary: string;
  checklist: string[];
  outcome: string;
  icon: "delivery" | "refund" | "warranty";
};

const PREVIEW_SLIDES: PreviewSlide[] = [
  {
    id: "delivery",
    tag: "Delivery dispute",
    title: "Prepaid order marked delivered, but never arrived",
    summary:
      "Turn scattered courier messages and order emails into a dated fact timeline ready for seller or platform escalation.",
    checklist: ["Order & invoice number", "Tracking status screenshots", "Support chat timeline"],
    outcome: "Clear written request asking for proof of delivery or refund.",
    icon: "delivery",
  },
  {
    id: "refund",
    tag: "Refund delay",
    title: "Order cancelled on time, refund still pending",
    summary:
      "Organise payment proofs and cancellation confirmations so every key amount, date, and reference is easy to verify.",
    checklist: ["Payment receipt & UTR", "Cancellation email", "Promised refund window"],
    outcome: "Structured follow-up draft with exact dates and reference IDs.",
    icon: "refund",
  },
  {
    id: "warranty",
    tag: "Warranty & repairs",
    title: "Defective appliance with repeated service visits",
    summary:
      "Track service job sheets, warranty validity, and fault photos in one tidy case before choosing your next resolution route.",
    checklist: ["Purchase invoice", "Warranty card copy", "Service job sheet records"],
    outcome: "Organised complaint summary ready for repair, replacement, or refund review.",
    icon: "warranty",
  },
];

function SlideIcon({ kind }: { kind: PreviewSlide["icon"] }) {
  if (kind === "delivery") return <PackageX size={20} aria-hidden="true" />;
  if (kind === "refund") return <RotateCcw size={20} aria-hidden="true" />;
  return <Wrench size={20} aria-hidden="true" />;
}

export function ReviewCarousel({ reviews = [] }: { reviews?: Review[] }) {
  const isVerifiedReviews = reviews.length > 0;
  const totalSlides = isVerifiedReviews ? reviews.length : PREVIEW_SLIDES.length;

  const [index, setIndex] = useState(0);
  const [paused, setPaused] = useState(false);

  const goNext = useCallback(() => {
    setIndex((current) => (current + 1) % totalSlides);
  }, [totalSlides]);

  const goPrev = useCallback(() => {
    setIndex((current) => (current - 1 + totalSlides) % totalSlides);
  }, [totalSlides]);

  useEffect(() => {
    if (paused || totalSlides <= 1) return;
    const id = window.setInterval(goNext, 6500);
    return () => window.clearInterval(id);
  }, [paused, totalSlides, goNext]);

  function handleKeyDown(event: React.KeyboardEvent<HTMLDivElement>) {
    if (event.key === "ArrowLeft") {
      event.preventDefault();
      goPrev();
    } else if (event.key === "ArrowRight") {
      event.preventDefault();
      goNext();
    }
  }

  return (
    <div
      className="review-shell"
      role="region"
      aria-roledescription="carousel"
      aria-label={isVerifiedReviews ? "User feedback" : "Illustrative problem-to-resolution examples"}
      onMouseEnter={() => setPaused(true)}
      onMouseLeave={() => setPaused(false)}
      onFocus={() => setPaused(true)}
      onBlur={() => setPaused(false)}
      onKeyDown={handleKeyDown}
      tabIndex={0}
    >
      {isVerifiedReviews ? (
        (() => {
          const current = reviews[index % reviews.length];
          return (
            <article className="review-card" key={`review-${index}`} aria-live="polite">
              <div className="review-stars" aria-label={`${current.rating ?? 0} out of 5 stars`}>
                {"★".repeat(Math.max(0, Math.min(5, current.rating ?? 0)))}
              </div>
              <blockquote className="review-quote">“{current.quote}”</blockquote>
              <div className="review-meta">
                <strong>{current.displayName}</strong>
                <span>{current.context}</span>
              </div>
            </article>
          );
        })()
      ) : (
        (() => {
          const slide = PREVIEW_SLIDES[index % PREVIEW_SLIDES.length];
          return (
            <article className="scenario-card" key={slide.id} aria-live="polite">
              <div className="scenario-top">
                <span className="scenario-badge">
                  <SlideIcon kind={slide.icon} />
                  {slide.tag}
                </span>
                <span className="scenario-label">Illustrative example · Not a review</span>
              </div>

              <h3>{slide.title}</h3>
              <p className="scenario-summary">{slide.summary}</p>

              <div className="scenario-grid">
                <div className="scenario-box">
                  <div className="scenario-box-title">
                    <FolderOpen size={15} aria-hidden="true" /> Evidence to collect
                  </div>
                  <ul>
                    {slide.checklist.map((item) => (
                      <li key={item}>{item}</li>
                    ))}
                  </ul>
                </div>
                <div className="scenario-box highlight">
                  <div className="scenario-box-title">
                    <FileCheck2 size={15} aria-hidden="true" /> Prepared output
                  </div>
                  <p>{slide.outcome}</p>
                </div>
              </div>
            </article>
          );
        })()
      )}

      <div className="carousel-controls">
        <button type="button" onClick={goPrev} aria-label="Previous slide">
          <ChevronLeft size={18} />
        </button>

        <div className="carousel-dots" role="tablist" aria-label="Choose slide">
          {Array.from({ length: totalSlides }).map((_, dotIndex) => (
            <button
              key={dotIndex}
              type="button"
              role="tab"
              aria-selected={dotIndex === index}
              aria-label={`Show slide ${dotIndex + 1} of ${totalSlides}`}
              className={dotIndex === index ? "active" : ""}
              onClick={() => setIndex(dotIndex)}
            />
          ))}
        </div>

        <button
          type="button"
          onClick={() => setPaused((value) => !value)}
          aria-label={paused ? "Resume auto-rotation" : "Pause auto-rotation"}
          title={paused ? "Resume" : "Pause"}
        >
          {paused ? <Play size={15} /> : <Pause size={15} />}
        </button>

        <button type="button" onClick={goNext} aria-label="Next slide">
          <ChevronRight size={18} />
        </button>
      </div>

      {!isVerifiedReviews && (
        <p className="carousel-footnote">
          Real user reviews will replace these example previews only after pilot users try THEERVU and give permission.
        </p>
      )}
    </div>
  );
}
