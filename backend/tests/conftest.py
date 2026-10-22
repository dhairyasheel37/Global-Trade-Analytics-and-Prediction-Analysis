import os
import shutil
import tempfile
import atexit
import sqlite3
from pathlib import Path
import pytest

# Determine original project root and data paths
TESTS_DIR = Path(__file__).resolve().parent
BACKEND_DIR = TESTS_DIR.parent
PROJECT_ROOT = BACKEND_DIR.parent
ORIGINAL_DATA_DIR = PROJECT_ROOT / "data"
ORIGINAL_DB_PATH = (ORIGINAL_DATA_DIR / "trade_data.db").resolve()

# Create isolated temporary directory for test execution
_TEMP_DIR = tempfile.mkdtemp(prefix="trade_test_db_")
_TEMP_DATA_DIR = Path(_TEMP_DIR).resolve()
_TEMP_DB_PATH = (_TEMP_DATA_DIR / "trade_data.db").resolve()

# Copy data/trade_data.db as a single standalone file into temp directory
if ORIGINAL_DB_PATH.exists():
    shutil.copy2(ORIGINAL_DB_PATH, _TEMP_DB_PATH)

# Set environment variables BEFORE any app modules or config are imported
os.environ["DATA_DIR"] = str(_TEMP_DATA_DIR)
os.environ["DB_PATH"] = str(_TEMP_DB_PATH)
os.environ["DATABASE_URL"] = f"sqlite:///{_TEMP_DB_PATH.as_posix()}"
os.environ["ENABLE_SYNC_SCHEDULER"] = "0"

# Intercept direct sqlite3 connections to the original database file
_real_sqlite3_connect = sqlite3.connect

def _isolated_sqlite3_connect(database, *args, **kwargs):
    try:
        if isinstance(database, (str, Path, os.PathLike)):
            if Path(database).resolve() == ORIGINAL_DB_PATH:
                database = str(_TEMP_DB_PATH)
    except Exception:
        pass
    return _real_sqlite3_connect(database, *args, **kwargs)

sqlite3.connect = _isolated_sqlite3_connect

def _cleanup():
    """Removes the isolated temporary directory after test session."""
    try:
        shutil.rmtree(_TEMP_DIR, ignore_errors=True)
    except Exception:
        pass

atexit.register(_cleanup)

def pytest_unconfigure(config):
    """Pytest hook executed after all tests complete."""
    _cleanup()
