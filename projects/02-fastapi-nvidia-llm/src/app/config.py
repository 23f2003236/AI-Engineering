"""Environment-based configuration — keys never hardcoded."""
from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class GatewayConfig:
    mock: bool
    api_key: str
    base_url: str
    model: str
    max_retries: int
    timeout_s: float

    @classmethod
    def from_env(cls) -> "GatewayConfig":
        mock = os.getenv("ATLAS_MOCK", "0") == "1"
        api_key = os.getenv("NVIDIA_API_KEY", "mock-key" if mock else "")
        model = os.getenv("NVIDIA_MODEL", "mock-model" if mock else "")
        if not mock:
            if not api_key:
                raise RuntimeError(
                    "NVIDIA_API_KEY set nahi hai (real mode). .env configure karo "
                    "ya ATLAS_MOCK=1 use karo. Key kabhi code me hardcode na karo."
                )
            if not model:
                raise RuntimeError(
                    "NVIDIA_MODEL required (real mode) — build.nvidia.com catalog se "
                    "verify karke set karo."
                )
        return cls(
            mock=mock,
            api_key=api_key,
            base_url=os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1"),
            model=model,
            max_retries=int(os.getenv("ATLAS_MAX_RETRIES", "3")),
            timeout_s=float(os.getenv("ATLAS_TIMEOUT_S", "60")),
        )
