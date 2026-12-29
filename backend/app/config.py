"""Paths the app needs, overridable with environment variables.

Defaults are relative to the repository root, so the same code works for
`npm start` (run from a clone) and in Docker (code lives in /app).
"""

import os
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    db_path: Path
    static_dir: Path

    @property
    def bank_file(self) -> Path:
        return self.data_dir / "bank-account.csv"

    @property
    def card_file(self) -> Path:
        return self.data_dir / "credit-card.json"


def load_settings() -> Settings:
    return Settings(
        data_dir=Path(os.environ.get("DATA_DIR", REPO_ROOT / "data")),
        db_path=Path(os.environ.get("DB_PATH", REPO_ROOT / "var" / "money.db")),
        static_dir=Path(os.environ.get("STATIC_DIR", REPO_ROOT / "frontend" / "dist")),
    )


settings = load_settings()
