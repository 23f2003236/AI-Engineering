"""Environment configuration for the AI Engineering Capstone."""
from __future__ import annotations

import os
from dataclasses import dataclass, field

DEFAULT_BASE_URL = "https://integrate.api.nvidia.com/v1"


class ConfigError(RuntimeError):
    """Raised when ATLAS_MOCK=0 lacks valid NVIDIA credentials."""


def _get_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _parse_api_keys(raw: str) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for pair in (raw or "").split(","):
        pair = pair.strip()
        if ":" in pair:
            key, tenant = pair.split(":", 1)
            if key.strip() and tenant.strip():
                mapping[key.strip()] = tenant.strip()
    return mapping


@dataclass(frozen=True)
class Settings:
    mock: bool = True
    db_path: str = "capstone.db"
    api_keys: dict[str, str] = field(
        default_factory=lambda: {"dev-tenant-a": "tenant-a", "dev-tenant-b": "tenant-b"}
    )
    rate_limit_per_min: int = 60
    min_relevance: float = 0.30
    nvidia_api_key: str | None = None
    nvidia_base_url: str = DEFAULT_BASE_URL
    nvidia_model: str | None = None

    @classmethod
    def from_env(cls) -> "Settings":
        keys_raw = os.getenv("ATLAS_API_KEYS", "dev-tenant-a:tenant-a,dev-tenant-b:tenant-b")
        return cls(
            mock=_get_bool("ATLAS_MOCK", True),
            db_path=os.getenv("ATLAS_DB_PATH", "capstone.db"),
            api_keys=_parse_api_keys(keys_raw),
            rate_limit_per_min=int(os.getenv("ATLAS_RATE_LIMIT_PER_MIN", "60")),
            min_relevance=float(os.getenv("ATLAS_MIN_RELEVANCE", "0.30")),
            nvidia_api_key=os.getenv("NVIDIA_API_KEY") or None,
            nvidia_base_url=os.getenv("NVIDIA_BASE_URL") or DEFAULT_BASE_URL,
            nvidia_model=os.getenv("NVIDIA_MODEL") or None,
        )

    def require_real_mode(self) -> None:
        missing = [
            k
            for k, v in {"NVIDIA_API_KEY": self.nvidia_api_key, "NVIDIA_MODEL": self.nvidia_model}.items()
            if not v or v.startswith("REPLACE_WITH") or v.startswith("nvapi-REPLACE")
        ]
        if missing:
            raise ConfigError(
                "ATLAS_MOCK=0 needs real values for: "
                + ", ".join(missing)
                + ". Verify model IDs at https://build.nvidia.com/ or keep ATLAS_MOCK=1."
            )
