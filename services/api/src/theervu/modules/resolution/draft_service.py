"""Complaint and request draft generator grounded strictly in confirmed facts."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DraftTemplateResult:
    """Generated editable draft with explicit placeholders for missing details."""

    recipient_label: str
    subject_line: str
    body_text: str


def build_complaint_draft(
    *,
    locale: str,
    user_name: str,
    case_reference: str,
    title: str,
    category_label: str,
    description: str,
    confirmed_facts: dict[str, str],
    evidence_filenames: list[str],
    route_name: str,
) -> DraftTemplateResult:
    """Generate a respectful, editable draft without fabricating missing fields."""

    seller = confirmed_facts.get("seller_or_brand") or "[Seller / Service Provider Name]"
    order_ref = confirmed_facts.get("order_reference") or "[Order / Invoice Reference]"
    incident_date = confirmed_facts.get("incident_date") or "[Date of Incident]"
    amount = confirmed_facts.get("amount") or "[Amount Involved]"
    outcome = confirmed_facts.get("expected_outcome") or "[Requested Refund / Repair / Replacement]"
    evidence_lines = (
        "\n".join(f"- {name}" for name in evidence_filenames)
        if evidence_filenames
        else "- [Attach invoice, payment receipt, and seller communication screenshots]"
    )

    if locale == "ta":
        subject = f"நுகர்வோர் புகார் / கோரிக்கை: {title} (குறிப்பு: {order_ref})"
        body = (
            f"அனுப்புநர்:\n{user_name}\n\n"
            f"பெறுநர்:\n{seller}\n"
            f"(பரிந்துரைக்கப்பட்ட வழி: {route_name})\n\n"
            f"பொருள்: {subject}\n\n"
            "மதிப்பிற்குரியீர்,\n\n"
            f"வகை: {category_label}\n"
            f"நடந்த தேதி: {incident_date}\n"
            f"ஆர்டர் / ரசீது எண்: {order_ref}\n"
            f"தொகை: {amount}\n\n"
            "விவரம் (பயனர் உறுதிப்படுத்தியது):\n"
            f"{description}\n\n"
            f"கோரப்படும் தீர்வு: {outcome}\n\n"
            "இணைக்கப்பட்ட ஆதாரங்கள்:\n"
            f"{evidence_lines}\n\n"
            "குறிப்பு: இது THEERVU மூலம் தயாரிக்கப்பட்ட வரைவு மட்டுமே. அனுப்பும் முன் அனைத்து விவரங்களையும் "
            "சரிபார்த்து நீங்களே அதிகாரப்பூர்வ சேனலில் சமர்ப்பிக்கவும்.\n"
            f"(THEERVU வழக்கு குறிப்பு: {case_reference})"
        )
        return DraftTemplateResult(
            recipient_label=seller,
            subject_line=subject,
            body_text=body,
        )

    subject = f"Consumer Complaint / Request: {title} (Ref: {order_ref})"
    body = (
        f"From:\n{user_name}\n\n"
        f"To:\nGrievance Officer / Customer Support, {seller}\n"
        f"(Suggested escalation channel: {route_name})\n\n"
        f"Subject: {subject}\n\n"
        "Dear Sir/Madam,\n\n"
        f"Issue Category: {category_label}\n"
        f"Date of Purchase / Incident: {incident_date}\n"
        f"Order / Reference Number: {order_ref}\n"
        f"Amount Involved: {amount}\n\n"
        "Summary of Facts (user-confirmed):\n"
        f"{description}\n\n"
        f"Requested Resolution: {outcome}\n\n"
        "Supporting Evidence:\n"
        f"{evidence_lines}\n\n"
        "Please acknowledge receipt of this request and provide a written resolution update.\n\n"
        "Yours sincerely,\n"
        f"{user_name}\n\n"
        "---\n"
        "Notice: This is an editable draft prepared for your review. THEERVU has NOT submitted "
        f"this complaint automatically. (Case reference: {case_reference})"
    )
    return DraftTemplateResult(
        recipient_label=seller,
        subject_line=subject,
        body_text=body,
    )
