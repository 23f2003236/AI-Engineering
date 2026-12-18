"""Configuration and report synthesizer implementations (Mock + NVIDIA)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Protocol

from langchain_core.messages import HumanMessage, SystemMessage

from .state import ResearchReport

DEFAULT_BASE_URL = "https://integrate.api.nvidia.com/v1"


class ConfigError(RuntimeError):
    """Raised when ATLAS_MOCK=0 lacks required NVIDIA credentials."""


def _get_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    mock: bool = True
    nvidia_api_key: str | None = None
    nvidia_base_url: str = DEFAULT_BASE_URL
    nvidia_model: str | None = None
    max_retries: int = 2

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            mock=_get_bool("ATLAS_MOCK", True),
            nvidia_api_key=os.getenv("NVIDIA_API_KEY") or None,
            nvidia_base_url=os.getenv("NVIDIA_BASE_URL") or DEFAULT_BASE_URL,
            nvidia_model=os.getenv("NVIDIA_MODEL") or None,
            max_retries=int(os.getenv("ATLAS_MAX_RETRIES", "2")),
        )

    def require_real_mode(self) -> None:
        missing = [
            key
            for key, val in {
                "NVIDIA_API_KEY": self.nvidia_api_key,
                "NVIDIA_MODEL": self.nvidia_model,
            }.items()
            if not val or val.startswith("REPLACE_WITH") or val.startswith("nvapi-REPLACE")
        ]
        if missing:
            raise ConfigError(
                "ATLAS_MOCK=0 requires real values for: "
                + ", ".join(missing)
                + ". Verify model IDs at https://build.nvidia.com/ or set ATLAS_MOCK=1."
            )


class ReportSynthesizer(Protocol):
    name: str

    def synthesize(
        self,
        topic: str,
        findings: list[str],
        sources: list[str],
        feedback: str = "",
    ) -> ResearchReport: ...


class MockSynthesizer:
    """Deterministic offline report synthesizer."""

    name = "mock-research-synthesizer"

    def synthesize(
        self,
        topic: str,
        findings: list[str],
        sources: list[str],
        feedback: str = "",
    ) -> ResearchReport:
        unique_sources = list(dict.fromkeys(sources))
        clean_findings = [f.strip() for f in findings if f.strip()]
        if not clean_findings:
            return ResearchReport(
                topic=topic,
                executive_summary=f"Insufficient verified evidence gathered for '{topic}'.",
                key_findings=["No primary tool results survived retry budget; manual follow-up recommended."],
                sources=[],
                approved=False,
                confidence_note="low (fallback mode)",
            )
        revision_note = f" Revised per feedback: {feedback.strip()}." if feedback.strip() else ""
        summary = (
            f"Research brief on '{topic}' synthesized from {len(unique_sources)} source(s): "
            f"{clean_findings[0][:160]}{revision_note}"
        )
        return ResearchReport(
            topic=topic,
            executive_summary=summary,
            key_findings=clean_findings[:5],
            sources=unique_sources,
            approved=False,
            confidence_note="verified-local-corpus",
        )


class NvidiaSynthesizer:
    """Real LLM report synthesizer using NVIDIA's OpenAI-compatible endpoint."""

    def __init__(self, *, api_key: str, base_url: str, model: str) -> None:
        from langchain_openai import ChatOpenAI

        self.name = f"nvidia:{model}"
        self._llm = ChatOpenAI(
            model=model,
            base_url=base_url,
            api_key=api_key,
            temperature=0.2,
        ).with_structured_output(ResearchReport)

    def synthesize(
        self,
        topic: str,
        findings: list[str],
        sources: list[str],
        feedback: str = "",
    ) -> ResearchReport:
        prompt = (
            f"Topic: {topic}\n"
            f"Findings:\n- " + "\n- ".join(findings) + "\n"
            f"Sources: {', '.join(sources)}\n"
            f"Reviewer feedback: {feedback or 'None'}\n"
            "Return a concise ResearchReport grounded strictly in these findings."
        )
        result = self._llm.invoke(
            [
                SystemMessage(content="You produce structured, grounded engineering research reports."),
                HumanMessage(content=prompt),
            ]
        )
        return result if isinstance(result, ResearchReport) else ResearchReport.model_validate(result)


def build_synthesizer(settings: Settings | None = None) -> ReportSynthesizer:
    cfg = settings or Settings.from_env()
    if cfg.mock:
        return MockSynthesizer()
    cfg.require_real_mode()
    return NvidiaSynthesizer(
        api_key=cfg.nvidia_api_key or "",
        base_url=cfg.nvidia_base_url,
        model=cfg.nvidia_model or "",
    )
