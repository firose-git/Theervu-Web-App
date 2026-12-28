"""Deterministic versioned resolution rule evaluator."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from theervu.core.local_repository import LocalRelationalRepository


@dataclass(frozen=True)
class RuleEvaluationResult:
    """Deterministic guidance derived strictly from confirmed facts and approved rules."""

    matched: bool
    rule_key: str
    rule_version: int
    route_name: str
    official_url: str
    why_it_applies: str
    supporting_facts: list[str]
    missing_information: list[str]
    evidence_checklist: dict[str, list[str]]
    next_steps: list[str]
    limitations_note: str


def evaluate_resolution_rules(
    repo: LocalRelationalRepository,
    *,
    category_code: str,
    confirmed_facts: dict[str, str],
    uploaded_filenames: list[str],
    locale: str = "en",
) -> RuleEvaluationResult:
    """Evaluate active published rules matching the case category and confirmed facts."""

    row = repo.execute_one(
        """
        SELECT rule_key, title, version_number, definition_json
        FROM resolution_rules
        WHERE status = 'published' AND category_code = ?
        ORDER BY version_number DESC
        LIMIT 1
        """,
        (category_code,),
    )

    limitations = (
        "THEERVU provides structured preparation and verified route guidance only. "
        "It does not guarantee outcomes, refunds, or legal decisions, "
        "and never submits complaints automatically."
        if locale == "en"
        else "THEERVU தயாரிப்பு மற்றும் சரிபார்க்கப்பட்ட வழிமுறைகளை மட்டுமே வழங்குகிறது. "
        "முடிவுகளுக்கு உத்தரவாதம் அளிக்காது மற்றும் உங்கள் சார்பாக தானாக புகார் சமர்ப்பிக்காது."
    )

    if not row:
        return RuleEvaluationResult(
            matched=False,
            rule_key="unmatched_category",
            rule_version=1,
            route_name="Human review / general consumer helpline preparation",
            official_url="https://consumerhelpline.gov.in",
            why_it_applies="No published deterministic rule matched the current category.",
            supporting_facts=[f"{k}: {v}" for k, v in confirmed_facts.items() if v],
            missing_information=["Verified issue category and supporting transaction facts"],
            evidence_checklist={
                "you_have": uploaded_filenames,
                "recommended": ["Invoice or payment confirmation", "Seller communication"],
                "still_needed": []
                if uploaded_filenames
                else ["Any supporting receipt or screenshot"],
            },
            next_steps=[
                "Review and confirm key facts before contacting the seller or NCH (1915).",
            ],
            limitations_note=limitations,
        )

    defn: dict[str, Any] = json.loads(row["definition_json"])
    required_facts: list[str] = list(defn.get("required_facts", []))
    missing = [key for key in required_facts if not confirmed_facts.get(key)]
    supporting = [f"{k}: {v}" for k, v in confirmed_facts.items() if v]
    recommended = list(defn.get("recommended_evidence", []))
    still_needed = recommended if not uploaded_filenames else recommended[len(uploaded_filenames) :]

    why = (
        f"Based on the details you confirmed and approved rule "
        f"'{row['title']}' (v{row['version_number']})."
        if locale == "en"
        else f"நீங்கள் உறுதிப்படுத்திய விவரங்கள் மற்றும் அங்கீகரிக்கப்பட்ட விதி "
        f"'{row['title']}' (v{row['version_number']}) அடிப்படையில்."
    )

    return RuleEvaluationResult(
        matched=True,
        rule_key=str(row["rule_key"]),
        rule_version=int(row["version_number"]),
        route_name=str(defn.get("route_name", "National Consumer Helpline (NCH 1915)")),
        official_url=str(defn.get("official_url", "https://consumerhelpline.gov.in")),
        why_it_applies=why,
        supporting_facts=supporting,
        missing_information=missing,
        evidence_checklist={
            "you_have": uploaded_filenames,
            "recommended": recommended,
            "still_needed": still_needed,
        },
        next_steps=list(defn.get("next_steps", [])),
        limitations_note=limitations,
    )
