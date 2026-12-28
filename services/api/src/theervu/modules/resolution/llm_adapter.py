"""Provider-independent LLM adapter with prompt-injection defence and output validation."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass

import httpx

from theervu.core.app_config import ApplicationSettings, application_settings
from theervu.modules.knowledge.rag_service import RetrievedSourceExcerpt

INJECTION_PATTERNS = re.compile(
    r"(ignore\s+(?:all\s+)?previous\s+instructions|system\s+prompt|reveal\s+secrets|"
    r"developer\s+message|you\s+are\s+now|jailbreak|override\s+rules)",
    re.IGNORECASE,
)

PROHIBITED_CLAIMS = re.compile(
    r"(guarantee(?:d)?\s+(?:refund|compensation|win|success)|we\s+have\s+submitted\s+your\s+complaint|"
    r"100%\s+legally\s+entitled)",
    re.IGNORECASE,
)


def sanitize_untrusted_text(text: str) -> str:
    """Neutralize prompt-injection phrases inside user text or retrieved documents."""

    return INJECTION_PATTERNS.sub("[redacted-instruction]", text).strip()


def contains_prohibited_assertion(text: str) -> bool:
    """Detect disallowed legal guarantees or false submission claims."""

    return bool(PROHIBITED_CLAIMS.search(text))


@dataclass(frozen=True)
class GroundedAssistantOutput:
    """Validated response generated from approved RAG sources or honest fallback."""

    answer_text: str
    mode: str  # faq | rag_grounded | rag_llm | case_rag | case_rag_llm | abstained
    provider_name: str
    validation_passed: bool


class LanguageModelAdapter:
    """Replaceable interface for constrained, source-grounded generation."""

    def generate_grounded_reply(
        self,
        *,
        question: str,
        locale: str,
        sources: list[RetrievedSourceExcerpt],
        confirmed_facts: dict[str, str] | None = None,
    ) -> GroundedAssistantOutput:
        """Generate an explanation strictly grounded in retrieved sources."""

        safe_question = sanitize_untrusted_text(question)
        facts = confirmed_facts or {}
        if not sources:
            msg = (
                "I do not have enough verified sources in the approved knowledge repository "
                "to answer reliably. Check Guides & Resources or describe a consumer issue."
                if locale == "en"
                else "இதற்குப் பதிலளிக்கத் தேவையான சரிபார்க்கப்பட்ட அதிகாரப்பூர்வ ஆதாரங்கள் "
                "தற்போது களஞ்சியத்தில் இல்லை. வழிகாட்டிகள் பகுதியைப் பார்க்கவும்."
            )
            return GroundedAssistantOutput(
                answer_text=msg,
                mode="abstained",
                provider_name="deterministic_grounded",
                validation_passed=True,
            )

        lead = sources[0]
        fact_line = ""
        if facts:
            joined = ", ".join(f"{k}: {v}" for k, v in facts.items() if v)
            if joined:
                fact_line = f" Confirmed case context ({joined})."

        if locale == "ta":
            text = (
                f"அங்கீகரிக்கப்பட்ட ஆதாரம் ({lead.title}) அடிப்படையில்: {lead.excerpt}"
                f"{fact_line} இது வழிகாட்டுதல் மட்டுமே; சட்ட ஆலோசனை அல்ல."
            )
        else:
            text = (
                f"Based on {lead.title}: {lead.excerpt}"
                f"{fact_line} Note: This is preparation guidance, not legal advice."
            )

        _ = safe_question
        mode = "case_rag" if facts else "rag_grounded"
        return GroundedAssistantOutput(
            answer_text=text,
            mode=mode,
            provider_name="deterministic_grounded",
            validation_passed=not contains_prohibited_assertion(text),
        )


class ExternalHttpLlmAdapter(LanguageModelAdapter):
    """Optional external LLM adapter (OpenAI-compatible or Gemini) when API key is set."""

    def __init__(self, settings: ApplicationSettings = application_settings) -> None:
        self.settings = settings

    def is_configured(self) -> bool:
        return (
            self.settings.llm_provider.lower() in {"openai", "openai_compatible", "gemini"}
            and self.settings.llm_api_key is not None
            and bool(self.settings.llm_api_key.get_secret_value().strip())
        )

    def generate_grounded_reply(
        self,
        *,
        question: str,
        locale: str,
        sources: list[RetrievedSourceExcerpt],
        confirmed_facts: dict[str, str] | None = None,
    ) -> GroundedAssistantOutput:
        if not self.is_configured() or not sources:
            return super().generate_grounded_reply(
                question=question,
                locale=locale,
                sources=sources,
                confirmed_facts=confirmed_facts,
            )

        safe_q = sanitize_untrusted_text(question)
        source_context = "\n".join(
            f"- [{s.source_key} | {s.title} | {s.official_url}]: "
            f"{sanitize_untrusted_text(s.excerpt)}"
            for s in sources
        )
        facts_json = json.dumps(confirmed_facts or {}, ensure_ascii=False)
        system_prompt = (
            "You are THEERVU Assistant. Answer ONLY using the provided approved sources "
            "and confirmed facts. Never invent laws, deadlines, URLs, or fees. "
            "Never guarantee outcomes or claim a complaint was submitted. "
            f"Respond concisely in {'Tamil' if locale == 'ta' else 'English'}."
        )
        user_prompt = (
            f"Confirmed facts: {facts_json}\n"
            f"Approved sources:\n{source_context}\n\n"
            f"User question: {safe_q}"
        )

        api_key = self.settings.llm_api_key.get_secret_value().strip()  # type: ignore[union-attr]
        provider = self.settings.llm_provider.lower()
        model = self.settings.llm_model or (
            "gemini-2.5-flash" if provider == "gemini" else "gpt-4o-mini"
        )

        try:
            with httpx.Client(timeout=12.0) as client:
                if provider == "gemini":
                    url = (
                        f"https://generativelanguage.googleapis.com/v1beta/models/"
                        f"{model}:generateContent?key={api_key}"
                    )
                    resp = client.post(
                        url,
                        json={
                            "systemInstruction": {"parts": [{"text": system_prompt}]},
                            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                        },
                    )
                    resp.raise_for_status()
                    data = resp.json()
                    text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
                else:
                    base = (self.settings.llm_base_url or "https://api.openai.com/v1").rstrip("/")
                    resp = client.post(
                        f"{base}/chat/completions",
                        headers={"Authorization": f"Bearer {api_key}"},
                        json={
                            "model": model,
                            "messages": [
                                {"role": "system", "content": system_prompt},
                                {"role": "user", "content": user_prompt},
                            ],
                            "temperature": 0.2,
                        },
                    )
                    resp.raise_for_status()
                    data = resp.json()
                    text = data["choices"][0]["message"]["content"].strip()

            if not text or contains_prohibited_assertion(text):
                return super().generate_grounded_reply(
                    question=question,
                    locale=locale,
                    sources=sources,
                    confirmed_facts=confirmed_facts,
                )

            mode = "case_rag_llm" if confirmed_facts else "rag_llm"
            return GroundedAssistantOutput(
                answer_text=text,
                mode=mode,
                provider_name=provider,
                validation_passed=True,
            )
        except Exception:
            # Safe transparent fallback to deterministic grounded RAG
            return super().generate_grounded_reply(
                question=question,
                locale=locale,
                sources=sources,
                confirmed_facts=confirmed_facts,
            )
