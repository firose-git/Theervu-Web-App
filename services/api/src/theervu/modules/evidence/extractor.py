"""Safe document text extraction, OCR provider interface, and candidate fact parser."""

from __future__ import annotations

import importlib
import re
import zlib
from dataclasses import dataclass, field


@dataclass(frozen=True)
class CandidateFactItem:
    """An unconfirmed fact candidate with provenance and confidence."""

    fact_type: str
    candidate_value: str
    source_page_number: int | None
    confidence: float


@dataclass(frozen=True)
class ExtractionOutput:
    """Result of running digital text or OCR extraction on an evidence file."""

    status: str  # completed | ocr_unavailable | ocr_required | failed
    extractor_name: str
    extracted_text: str
    safe_failure_code: str | None = None
    candidates: list[CandidateFactItem] = field(default_factory=list)


class OcrProvider:
    """Replaceable OCR interface for scanned PDFs and image uploads."""

    name: str = "none"

    def recognise(self, content: bytes, media_type: str, locale: str) -> ExtractionOutput:
        """Return safe unavailable state when no OCR provider is configured."""

        _ = (content, media_type, locale)
        return ExtractionOutput(
            status="ocr_unavailable",
            extractor_name="ocr_none",
            extracted_text="",
            safe_failure_code="OCR_PROVIDER_NOT_CONFIGURED",
        )


def _extract_pdf_text_pymupdf(content: bytes) -> str | None:
    """Use PyMuPDF (fitz) when installed in the runtime environment."""

    try:
        fitz = importlib.import_module("fitz")
    except ImportError:
        return None
    parts: list[str] = []
    with fitz.open(stream=content, filetype="pdf") as document:
        for index, page in enumerate(document):
            if index >= 25:
                break
            parts.append(page.get_text("text"))
    return "\n".join(parts).strip()


MAX_PDF_COMPRESSED_STREAM_BYTES = 2_000_000
MAX_PDF_DECOMPRESSED_STREAM_BYTES = 2_000_000


def _extract_pdf_text_builtin(content: bytes) -> str:
    """Extract literal text strings from uncompressed or FlateDecode PDF content streams."""

    chunks: list[bytes] = [content]
    for match in re.finditer(rb"stream[\r\n]+(.*?)[\r\n]+endstream", content, re.DOTALL):
        raw_stream = match.group(1)
        if len(raw_stream) > MAX_PDF_COMPRESSED_STREAM_BYTES:
            continue
        try:
            decompressor = zlib.decompressobj()
            decompressed = decompressor.decompress(
                raw_stream, MAX_PDF_DECOMPRESSED_STREAM_BYTES
            )
            chunks.append(decompressed)
        except zlib.error:
            # Skip malformed/non-zlib streams safely without crashing extraction.
            continue

    extracted: list[str] = []
    for block in chunks:
        for text_match in re.finditer(rb"\(([^()\\]{2,200})\)\s*Tj", block):
            decoded = text_match.group(1).decode("latin-1", errors="ignore").strip()
            if decoded and any(ch.isalnum() for ch in decoded):
                extracted.append(decoded)
        if len(" ".join(extracted)) > 16000:
            break
    return " ".join(extracted).strip()


def extract_candidate_facts(text: str, page_number: int | None = 1) -> list[CandidateFactItem]:
    """Identify structured candidate facts from text without confirming them."""

    if not text:
        return []

    candidates: list[CandidateFactItem] = []
    seen: set[tuple[str, str]] = set()

    def add(fact_type: str, value: str, confidence: float) -> None:
        cleaned = " ".join(value.split())[:180]
        if not cleaned or (fact_type, cleaned.lower()) in seen:
            return
        seen.add((fact_type, cleaned.lower()))
        candidates.append(
            CandidateFactItem(
                fact_type=fact_type,
                candidate_value=cleaned,
                source_page_number=page_number,
                confidence=confidence,
            )
        )

    for match in re.finditer(
        r"(?:order(?:\s*id|\s*no\.?|\s*#)?|invoice(?:\s*no\.?)?|ref(?:erence)?)\s*[:#-]?\s*([A-Za-z0-9-]{4,32})",
        text,
        re.IGNORECASE,
    ):
        add("order_reference", match.group(1), 0.78)

    for match in re.finditer(
        r"(?:INR|Rs\.?|₹)\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)",
        text,
        re.IGNORECASE,
    ):
        add("amount", f"INR {match.group(1)}", 0.8)

    for match in re.finditer(
        r"\b(\d{4}-\d{2}-\d{2}|\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\b",
        text,
    ):
        add("incident_date", match.group(1), 0.7)

    for match in re.finditer(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", text):
        add("seller_contact_email", match.group(0), 0.85)

    return candidates[:15]


def run_evidence_extraction(
    *,
    content: bytes,
    media_type: str,
    locale: str = "en",
    ocr_provider: OcrProvider | None = None,
) -> ExtractionOutput:
    """Safely extract text and unconfirmed candidate facts from validated bytes."""

    media = media_type.lower()
    if media == "text/plain":
        text = content[:250_000].decode("utf-8", errors="replace").strip()
        return ExtractionOutput(
            status="completed",
            extractor_name="plain_text",
            extracted_text=text[:4000],
            candidates=extract_candidate_facts(text, page_number=1),
        )

    if media in {"application/pdf", "application/x-pdf"}:
        pymupdf_text = _extract_pdf_text_pymupdf(content)
        if pymupdf_text is not None:
            if pymupdf_text:
                return ExtractionOutput(
                    status="completed",
                    extractor_name="pymupdf",
                    extracted_text=pymupdf_text[:4000],
                    candidates=extract_candidate_facts(pymupdf_text, page_number=1),
                )
        builtin_text = _extract_pdf_text_builtin(content)
        if builtin_text:
            return ExtractionOutput(
                status="completed",
                extractor_name="pdf_stream_parser",
                extracted_text=builtin_text[:4000],
                candidates=extract_candidate_facts(builtin_text, page_number=1),
            )
        provider = ocr_provider or OcrProvider()
        res = provider.recognise(content, media, locale)
        if res.status == "ocr_unavailable":
            return ExtractionOutput(
                status="ocr_required",
                extractor_name="pdf_stream_parser",
                extracted_text="",
                safe_failure_code="SCANNED_PDF_OCR_UNAVAILABLE",
            )
        return res

    if media.startswith("image/"):
        provider = ocr_provider or OcrProvider()
        return provider.recognise(content, media, locale)

    return ExtractionOutput(
        status="failed",
        extractor_name="unsupported",
        extracted_text="",
        safe_failure_code="UNSUPPORTED_EXTRACTION_FORMAT",
    )
