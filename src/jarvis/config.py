from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    api_key: str | None
    model: str
    data_dir: Path


def load_settings() -> Settings:
    load_dotenv()
    root = Path.cwd()
    return Settings(
        api_key=os.getenv("OPENAI_API_KEY") or None,
        model=os.getenv("JARVIS_MODEL", "gpt-6.2-astra"),
        data_dir=root / "data",
    )

