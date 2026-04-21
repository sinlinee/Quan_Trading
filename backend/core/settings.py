"""Runtime configuration and environment loading helpers."""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path


def ensure_runtime_env_loaded():
    """Load runtime variables from backend/qt.env if present."""
    env_path = Path(__file__).resolve().parents[1] / "qt.env"
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


ensure_runtime_env_loaded()


def _env_bool(name, default=False):
    """Parse a boolean environment variable."""
    raw_value = os.getenv(name)
    if raw_value is None:
        return default
    return raw_value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class RuntimeConfig:
    """Describe current Flask runtime configuration."""

    host: str
    port: int
    debug: bool
    postgres_table: str
    sqlalchemy_echo: bool


def load_runtime_config():
    """Load runtime configuration from environment variables."""
    ensure_runtime_env_loaded()
    return RuntimeConfig(
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "5000")),
        debug=_env_bool("FLASK_DEBUG", True),
        postgres_table=os.getenv("POSTGRES_TABLE", "stock_prices"),
        sqlalchemy_echo=_env_bool("SQLALCHEMY_ECHO", False),
    )
