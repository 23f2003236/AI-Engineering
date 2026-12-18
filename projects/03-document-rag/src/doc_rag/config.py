"""Configuration for the Document RAG Assistant.

Everything is env-driven so the same code runs offline (mock mode) and against
NVIDIA hosted models (real mode) without edits.
"""
from __future__ import annotations

import os
from dataclasses import dataclass

DEFAULT_BASE_URL = "https://integrate.api.nvidia.com/v1"


class ConfigError(RuntimeError):
    """Raised when real mode is requested but required settings are missing."""


def _get_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _get_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        return int(raw)
    except ValueError as exc:  # fail fast, with the variable name
        raise ConfigError(f"{name} must be an integer, got {raw!r}") from exc


@dataclass(frozen=True)
class Settings:
    mock: bool = True
    db_path: str = "atlas_rag.db"
    nvidia_api_key: str | None = None
    nvidia_base_url: str = DEFAULT_BASE_URL
    nvidia_model: str | None = None
    nvidia_embed_model: str | None = None
    chunk_size: int = 800
    chunk_overlap: int = 120
    top_k: int = 4

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            mock=_get_bool("ATLAS_MOCK", True),
            db_path=os.getenv("ATLAS_DB_PATH", "atlas_rag.db"),
            nvidia_api_key=os.getenv("NVIDIA_API_KEY") or None,
            nvidia_base_url=os.getenv("NVIDIA_BASE_URL") or DEFAULT_BASE_URL,
            nvidia_model=os.getenv("NVIDIA_MODEL") or None,
            nvidia_embed_model=os.getenv("NVIDIA_EMBED_MODEL") or None,
            chunk_size=_get_int("ATLAS_CHUNK_SIZE", 800),
            chunk_overlap=_get_int("ATLAS_CHUNK_OVERLAP", 120),
            top_k=_get_int("ATLAS_TOP_K", 4),
        )

    def require_real_mode_settings(self) -> None:
        """Validate real-mode settings. Called lazily when a real client is built."""
        missing = [
            name
            for name, value in {
                "NVIDIA_API_KEY": self.nvidia_api_key,
                "NVIDIA_MODEL": self.nvidia_model,
                "NVIDIA_EMBED_MODEL": self.nvidia_embed_model,
            }.items()
            if not value or value.startswith("REPLACE_WITH")
        ]
        if missing:
            raise ConfigError(
                "ATLAS_MOCK=0 (real mode) needs these env vars set with real values: "
                + ", ".join(missing)
                + ". Verify model IDs in the current catalog at https://build.nvidia.com/ "
                "before first use. Or set ATLAS_MOCK=1 to explore offline."
            )
