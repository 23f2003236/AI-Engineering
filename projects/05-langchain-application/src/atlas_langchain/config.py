"""Environment configuration and ChatModel factory."""
from __future__ import annotations

import os
from dataclasses import dataclass

from langchain_core.language_models.chat_models import BaseChatModel

DEFAULT_BASE_URL = "https://integrate.api.nvidia.com/v1"


class ConfigError(RuntimeError):
    """Raised when ATLAS_MOCK=0 is requested without valid NVIDIA credentials."""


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
    temperature: float = 0.2

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            mock=_get_bool("ATLAS_MOCK", True),
            nvidia_api_key=os.getenv("NVIDIA_API_KEY") or None,
            nvidia_base_url=os.getenv("NVIDIA_BASE_URL") or DEFAULT_BASE_URL,
            nvidia_model=os.getenv("NVIDIA_MODEL") or None,
            temperature=float(os.getenv("ATLAS_TEMPERATURE", "0.2")),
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
                + ". Verify current model IDs at https://build.nvidia.com/ or keep ATLAS_MOCK=1."
            )


def build_chat_model(settings: Settings | None = None) -> BaseChatModel:
    """Return DeterministicAtlasChatModel in mock mode or ChatOpenAI(NVIDIA) in real mode."""
    cfg = settings or Settings.from_env()
    if cfg.mock:
        from .mock_model import DeterministicAtlasChatModel

        return DeterministicAtlasChatModel()

    cfg.require_real_mode()
    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        model=cfg.nvidia_model or "",
        base_url=cfg.nvidia_base_url,
        api_key=cfg.nvidia_api_key or "",
        temperature=cfg.temperature,
    )
