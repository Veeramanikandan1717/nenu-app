"""Point the app at a throwaway database before it is imported."""

import os
import tempfile
from pathlib import Path

import pytest

_tmp = Path(tempfile.mkdtemp(prefix="money-test-"))
os.environ["DB_PATH"] = str(_tmp / "api.db")
os.environ["STATIC_DIR"] = str(_tmp / "no-frontend")

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data"


@pytest.fixture
def data_dir() -> Path:
    return DATA_DIR
