"""Env-driven configuration for Production RAG."""
from __future__ import annotations

import os
from dataclasses import dataclass

DEFAULT_BASE_URL = "https://integrate.api.nvidia.com/v1"


class ConfigError(RuntimeError):
    """Real mode requested but required env vars are missing/placeholder."""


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
    except ValueError as exc:
        raise ConfigError(f"{name} must be an integer, got {raw!r}") from exc


def _get_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        return float(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} must be a number, got {raw!r}") from exc


@dataclass(frozen=True)
class Settings:
    mock: bool = True
    db_path: str = "atlas_prod_rag.db"
    golden_path: str = "data/golden_set.json"
    nvidia_api_key: str | None = None
    nvidia_base_url: str = DEFAULT_BASE_URL
    nvidia_model: str | None = None
    nvidia_embed_model: str | None = None
    chunk_size: int = 700
    chunk_overlap: int = 100
    top_k: int = 4
    candidates: int = 12
    min_relevance: float = 0.35
    cache_ttl_s: float = 300.0
    cache_max_entries: int = 512

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            mock=_get_bool("ATLAS_MOCK", True),
            db_path=os.getenv("ATLAS_DB_PATH", "atlas_prod_rag.db"),
            golden_path=os.getenv("ATLAS_GOLDEN_PATH", "data/golden_set.json"),
            nvidia_api_key=os.getenv("NVIDIA_API_KEY") or None,
            nvidia_base_url=os.getenv("NVIDIA_BASE_URL") or DEFAULT_BASE_URL,
            nvidia_model=os.getenv("NVIDIA_MODEL") or None,
            nvidia_embed_model=os.getenv("NVIDIA_EMBED_MODEL") or None,
            chunk_size=_get_int("ATLAS_CHUNK_SIZE", 700),
            chunk_overlap=_get_int("ATLAS_CHUNK_OVERLAP", 100),
            top_k=_get_int("ATLAS_TOP_K", 4),
            candidates=_get_int("ATLAS_CANDIDATES", 12),
            min_relevance=_get_float("ATLAS_MIN_RELEVANCE", 0.35),
            cache_ttl_s=_get_float("ATLAS_CACHE_TTL_S", 300.0),
            cache_max_entries=_get_int("ATLAS_CACHE_MAX_ENTRIES", 512),
        )

    def require_real_mode_settings(self) -> None:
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
                "ATLAS_MOCK=0 needs real values for: "
                + ", ".join(missing)
                + ". Verify model IDs in the current catalog at https://build.nvidia.com/. "
                "Or set ATLAS_MOCK=1 for the offline demo."
            )
