from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache

from dotenv import load_dotenv


DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str | None
    gemini_model: str

    @classmethod
    def from_environment(cls) -> "Settings":
        load_dotenv()

        api_key = os.getenv("GEMINI_API_KEY", "").strip() or None

        gemini_model = (
            os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip()
            or DEFAULT_GEMINI_MODEL
        )

        return cls(
            gemini_api_key=api_key,
            gemini_model=gemini_model,
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings.from_environment()