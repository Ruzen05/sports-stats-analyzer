"""Configuration loader for sports-stats-analyzer."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    """Application settings."""

    db_path: Path
    default_window: int


def load_settings(db_path: str | Path | None = None) -> Settings:
    """Load database and analytics window settings."""
    load_dotenv()
    raw_db = db_path or os.getenv("SPORTS_DB_PATH", "data/sports_stats.db")
    window = int(os.getenv("SPORTS_DEFAULT_WINDOW", "5"))
    return Settings(db_path=Path(raw_db), default_window=max(1, window))
