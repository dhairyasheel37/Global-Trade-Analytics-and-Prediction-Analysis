import os
from pathlib import Path
from typing import Dict, Any

# Base Paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
ENV_FILE = Path(os.getenv("ENV_FILE_PATH", str(PROJECT_ROOT / ".env"))).resolve()


def load_env_file():
    """Auto-load key-value pairs from .env in project root if present."""
    if ENV_FILE.exists():
        try:
            with open(ENV_FILE, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        k, v = line.split("=", 1)
                        k = k.strip()
                        v = v.strip().strip("'\"")
                        os.environ[k] = v
        except Exception:
            pass


load_env_file()

DATA_DIR = Path(os.getenv("DATA_DIR", PROJECT_ROOT / "data"))
RAW_DATA_DIR = DATA_DIR / "raw"
DB_PATH = Path(os.getenv("DB_PATH", DATA_DIR / "trade_data.db"))
DEFAULT_CSV_PATH = RAW_DATA_DIR / "TradeData_8_20_2026_11_4_38.csv"

# Ensure data directories exist
DATA_DIR.mkdir(parents=True, exist_ok=True)
RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)


def get_smtp_config() -> Dict[str, Any]:
    """Returns current SMTP settings from environment with dynamic reload."""
    load_env_file()
    host = os.getenv("SMTP_HOST", "").strip()
    try:
        port = int(os.getenv("SMTP_PORT", "587"))
    except ValueError:
        port = 587
    user = os.getenv("SMTP_USER", "").strip()
    password = os.getenv("SMTP_PASSWORD", "").strip()
    from_email = os.getenv("SMTP_FROM", "briefings@globaltrade.analytics").strip()
    use_tls = os.getenv("SMTP_USE_TLS", "true").lower() in ("true", "1", "yes")

    return {
        "is_configured": bool(host),
        "host": host,
        "port": port,
        "user": user,
        "password": password,
        "from_email": from_email,
        "use_tls": use_tls,
    }


def update_smtp_config(
    host: str,
    port: int,
    user: str,
    password: str,
    from_email: str,
    use_tls: bool = True,
):
    """Updates SMTP environment variables and persists them to .env file."""
    clean_pass = (
        password.strip().replace(" ", "")
        if len(password.strip().replace(" ", "")) == 16
        else password.strip()
    )
    os.environ["SMTP_HOST"] = host.strip()
    os.environ["SMTP_PORT"] = str(port)
    os.environ["SMTP_USER"] = user.strip()
    if clean_pass:
        os.environ["SMTP_PASSWORD"] = clean_pass
    os.environ["SMTP_FROM"] = from_email.strip()
    os.environ["SMTP_USE_TLS"] = "true" if use_tls else "false"

    lines = []
    if ENV_FILE.exists():
        try:
            with open(ENV_FILE, "r", encoding="utf-8") as f:
                lines = f.readlines()
        except Exception:
            lines = []

    config_keys = {
        "SMTP_HOST": host.strip(),
        "SMTP_PORT": str(port),
        "SMTP_USER": user.strip(),
        "SMTP_FROM": from_email.strip(),
        "SMTP_USE_TLS": "true" if use_tls else "false",
    }
    if clean_pass:
        config_keys["SMTP_PASSWORD"] = clean_pass

    new_lines = []
    seen = set()
    for line in lines:
        matched = False
        for k in config_keys:
            if line.strip().startswith(f"{k}="):
                new_lines.append(f"{k}={config_keys[k]}\n")
                seen.add(k)
                matched = True
                break
        if not matched:
            new_lines.append(line)

    for k, v in config_keys.items():
        if k not in seen:
            new_lines.append(f"{k}={v}\n")

    try:
        with open(ENV_FILE, "w", encoding="utf-8") as f:
            f.writelines(new_lines)
    except Exception:
        pass


# Database Configuration
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DB_PATH.as_posix()}")

# Deployment Environment & Security Configuration
APP_ENV = os.getenv("APP_ENV", os.getenv("ENV", "development")).strip().lower()
DEFAULT_DEV_SECRET_KEY = "global_trade_system_super_secret_jwt_key_2026_secure"
SECRET_KEY = os.getenv("JWT_SECRET_KEY", DEFAULT_DEV_SECRET_KEY)
IS_DEFAULT_SECRET = SECRET_KEY == DEFAULT_DEV_SECRET_KEY
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

# Strict CORS Origins Configuration (comma-separated)
_raw_cors = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000,http://localhost,http://127.0.0.1",
)
CORS_ORIGINS = [o.strip() for o in _raw_cors.split(",") if o.strip()]

# Expected Columns Specification
REQUIRED_COLUMNS = [
    "refYear",
    "reporterISO",
    "reporterDesc",
    "partnerISO",
    "partnerDesc",
    "flowCode",
    "flowDesc",
    "cmdCode",
    "cmdDesc",
    "primaryValue",
    "fobvalue",
    "cifvalue",
    "netWgt",
    "grossWgt",
    "qty",
]

NUMERIC_COLUMNS = [
    "primaryValue",
    "fobvalue",
    "cifvalue",
    "netWgt",
    "grossWgt",
    "qty",
    "tradeValue",
]
