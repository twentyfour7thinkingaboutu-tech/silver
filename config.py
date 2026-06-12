"""
config.py — Centralised configuration loaded from environment variables.

All secrets are read from a .env file via python-dotenv. Nothing is
hard-coded here; if a required value is missing the app exits early
with a clear error message rather than failing silently later.
"""

import os
import sys
import logging
from pathlib import Path

from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Load .env (silently ignored if file is absent — env vars may be injected
# directly in production via Docker / systemd / etc.)
# ---------------------------------------------------------------------------
load_dotenv(Path(__file__).parent / ".env")


def _require(name: str) -> str:
    """Return the value of an env-var or abort with an informative message."""
    value = os.getenv(name, "").strip()
    if not value:
        logging.critical("Required environment variable '%s' is not set. "
                         "Copy .env.example → .env and fill in all values.", name)
        sys.exit(1)
    return value


# ---------------------------------------------------------------------------
# Public configuration constants
# ---------------------------------------------------------------------------

# Telegram Bot Token issued by @BotFather
BOT_TOKEN: str = _require("BOT_TOKEN")

# The single Telegram user-ID that is allowed to operate the bot
OWNER_ID: int = int(_require("OWNER_ID"))

# SilverSMM24 REST API key
SMM_API_KEY: str = _require("SMM_API_KEY")

# SilverSMM24 API base URL (v2)
SMM_API_URL: str = "https://silversmm24.com/api/v2"

# SQLite database file path (relative to project root)
DATABASE_PATH: str = os.getenv("DATABASE_PATH", "silversmm.db")

# Pagination — how many services to show per page
PAGE_SIZE: int = int(os.getenv("PAGE_SIZE", "8"))

# Logging level (DEBUG | INFO | WARNING | ERROR)
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO").upper()
