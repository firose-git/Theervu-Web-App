"""Bilingual Tamil/English issue classifier with confidence and clarification detection."""

from __future__ import annotations

from dataclasses import dataclass

CATEGORY_SIGNALS: list[tuple[str, str, tuple[str, ...]]] = [
    (
        "non_delivery",
        "Product not delivered",
        (
            "not delivered",
            "never arrived",
            "missing delivery",
            "undelivered",
            "courier",
            "shipping delay",
            "marked delivered",
            "டெலிவரி",
            "வரவில்லை",
            "பொருள் வரல",
        ),
    ),
    (
        "refund_replacement",
        "Refund or replacement",
        (
            "refund",
            "return",
            "cancel",
            "replacement",
            "money back",
            "reimbursement",
            "பணம் திரும்ப",
            "ரீஃபண்ட்",
            "ரத்து",
        ),
    ),
    (
        "defective_product",
        "Defective product",
        (
            "defective",
            "damaged",
            "broken",
            "faulty",
            "not working",
            "fake",
            "wrong item",
            "பழுது",
            "சேதம்",
            "உடைந்த",
        ),
    ),
    (
        "warranty_repairs",
        "Warranty and repairs",
        (
            "warranty",
            "repair",
            "service center",
            "guarantee",
            "job sheet",
            "after-sales",
            "உத்தரவாதம்",
            "வாரண்டி",
            "சர்வீஸ்",
        ),
    ),
    (
        "billing_overcharge",
        "Billing or overcharging",
        (
            "overcharge",
            "extra charge",
            "billing",
            "duplicate payment",
            "wrong bill",
            "fee",
            "அதிக கட்டணம்",
            "பில்",
        ),
    ),
    (
        "service_quality",
        "Service quality issue",
        (
            "poor service",
            "incomplete service",
            "technician",
            "installation",
            "delayed service",
            "சேவை",
        ),
    ),
]


@dataclass(frozen=True)
class ClassificationResult:
    """Issue classification output with confidence and clarification prompts."""

    category_code: str
    category_label: str
    jurisdiction_code: str
    confidence: float
    needs_clarification: bool
    clarification_questions: list[str]
    matched_signals: list[str]


def classify_problem(
    *,
    description: str,
    selected_category_label: str | None = None,
    confirmed_facts: dict[str, str] | None = None,
    locale: str = "en",
) -> ClassificationResult:
    """Classify issue deterministically using text signals and confirmed facts."""

    text = f"{selected_category_label or ''} {description}".lower()
    best_code = "refund_replacement"
    best_label = selected_category_label or "Refund or replacement"
    best_hits: list[str] = []

    for code, label, keywords in CATEGORY_SIGNALS:
        hits = [kw for kw in keywords if kw in text]
        if selected_category_label and selected_category_label.lower() == label.lower():
            hits.append("user_selected_category")
        if len(hits) > len(best_hits):
            best_hits = hits
            best_code = code
            best_label = label

    confidence = min(0.95, 0.35 + 0.18 * len(best_hits))
    facts = confirmed_facts or {}
    questions: list[str] = []
    if not facts.get("seller_or_brand"):
        questions.append(
            "Who is the seller, store, or service provider?"
            if locale == "en"
            else "விற்பனையாளர் அல்லது சேவை நிறுவனம் எது?"
        )
    if not facts.get("amount"):
        questions.append(
            "What approximate amount is involved (if any)?"
            if locale == "en"
            else "எவ்வளவு தொகை சம்பந்தப்பட்டது?"
        )
    if not facts.get("incident_date"):
        questions.append(
            "Approximately when did the purchase or issue happen?"
            if locale == "en"
            else "இந்தப் பிரச்சினை எப்போது நடந்தது?"
        )

    return ClassificationResult(
        category_code=best_code,
        category_label=best_label,
        jurisdiction_code="IN-TN",
        confidence=round(confidence, 2),
        needs_clarification=confidence < 0.55 or len(questions) >= 2,
        clarification_questions=questions,
        matched_signals=best_hits,
    )
