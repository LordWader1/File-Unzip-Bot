import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env", encoding="utf-8-sig")

_CONFIG_ERRORS: list[str] = []
_TRUE_VALUES = ("1", "true", "yes", "on")
_FALSE_VALUES = ("0", "false", "no", "off")
_INVALID_DB_NAME_CHARS = (" ", ".", "$", "/", "\\", "\x00", '"')


def _get_bool(key: str, default: bool = False) -> bool:
    val = os.environ.get(key)
    if val is None or val.strip() == "":
        return default
    normalized = val.strip().lower()
    if normalized in _TRUE_VALUES:
        return True
    if normalized in _FALSE_VALUES:
        return False
    _CONFIG_ERRORS.append(
        f"{key} must be a boolean (true/false, 1/0, yes/no, on/off; got {val!r})."
    )
    return default


def _parse_admin_ids(raw: str) -> list[int]:
    admin_ids: list[int] = []
    for part in raw.split(","):
        token = part.strip()
        if not token:
            continue
        if token.isascii() and token.isdigit():
            uid = int(token)
            if uid <= 0:
                _CONFIG_ERRORS.append(
                    f"ADMIN_IDS entries must be positive integers (got {token!r})."
                )
            elif uid not in admin_ids:
                admin_ids.append(uid)
        else:
            _CONFIG_ERRORS.append(
                f"ADMIN_IDS must be comma-separated positive integers (got {token!r})."
            )
    return admin_ids


def _get_int(key: str, default: int) -> int:
    val = os.environ.get(key)
    if val is None or val.strip() == "":
        return default
    try:
        return int(val.strip())
    except ValueError:
        _CONFIG_ERRORS.append(f"{key} must be an integer (got {val!r}).")
        return default


def _normalize_username(val: str) -> str:
    val = val.strip()
    lower = val.lower()
    for prefix in ("https://t.me/", "http://t.me/", "t.me/", "https://telegram.me/", "http://telegram.me/", "telegram.me/"):
        if lower.startswith(prefix):
            val = val[len(prefix):].split("?", 1)[0].split("/", 1)[0]
            break
    val = val.lstrip("@").strip()
    return f"@{val}" if val else ""


API_ID = _get_int("API_ID", 0)
API_HASH = os.environ.get("API_HASH", "").strip()
BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
MONGO_URI = os.environ.get("MONGO_URI", "").strip()
DATABASE_NAME = (os.environ.get("DATABASE_NAME") or "").strip() or "zipextractor"

# Owner & Official Channel Details
OWNER_USERNAME = _normalize_username(os.environ.get("OWNER_USERNAME", "@Im_MrDoom"))
CHANNEL_USERNAME = _normalize_username(os.environ.get("CHANNEL_USERNAME", "@Doom_bots"))
OWNER_URL = f"https://t.me/{OWNER_USERNAME.lstrip('@')}" if OWNER_USERNAME else ""
CHANNEL_URL = f"https://t.me/{CHANNEL_USERNAME.lstrip('@')}" if CHANNEL_USERNAME else ""

# Comma-separated admin IDs
ADMIN_IDS = _parse_admin_ids(os.environ.get("ADMIN_IDS", ""))

MAX_FILE_SIZE_MB = _get_int("MAX_FILE_SIZE_MB", 2000)  # Per-file / single ZIP max (0 = Unlimited up to Telegram max)
FREE_DAILY_LIMIT = _get_int("FREE_DAILY_LIMIT", -1)  # -1 = Unlimited
FREE_COOLDOWN_SECONDS = _get_int("FREE_COOLDOWN_SECONDS", 0)
PREMIUM_DAILY_LIMIT = _get_int("PREMIUM_DAILY_LIMIT", 0)  # <= 0 = Unlimited
PREMIUM_DEFAULT_DAYS = _get_int("PREMIUM_DEFAULT_DAYS", 30)
TIMEZONE = (os.environ.get("TIMEZONE") or "").strip() or "Asia/Kolkata"

# Split Archive & Auto-Split Defaults (can be managed dynamically via Admin Panel)
SPLIT_ENABLED = _get_bool("SPLIT_ENABLED", True)
SPLIT_FREE_DAILY_LIMIT = _get_int("SPLIT_FREE_DAILY_LIMIT", -1)  # -1 = Unlimited, 0 = Disabled, >0 = Daily cap
SPLIT_PREMIUM_DAILY_LIMIT = _get_int("SPLIT_PREMIUM_DAILY_LIMIT", 0)  # <= 0 = Unlimited, >0 = Daily cap
SPLIT_FREE_MAX_TOTAL_MB = _get_int("SPLIT_FREE_MAX_TOTAL_MB", 10240)  # Default 10 GB (0 = Unlimited)
SPLIT_PREMIUM_MAX_TOTAL_MB = _get_int("SPLIT_PREMIUM_MAX_TOTAL_MB", 0)  # Default 0 = Unlimited
SPLIT_MAX_PARTS = _get_int("SPLIT_MAX_PARTS", 50)  # Default 50 parts per queue (0 = Unlimited)
SPLIT_QUEUE_TIMEOUT_SECONDS = _get_int("SPLIT_QUEUE_TIMEOUT_SECONDS", 3600)  # Default 1 hour (0 = Never expire)
MAX_CONCURRENT_TASKS = _get_int("MAX_CONCURRENT_TASKS", 0)  # Default 0 = Unlimited
AUTO_SPLIT_ENABLED = _get_bool("AUTO_SPLIT_ENABLED", True)
AUTO_SPLIT_CHUNK_MB = _get_int("AUTO_SPLIT_CHUNK_MB", 1900)  # Default 1900 MiB (< Telegram 2 GB limit)

# Force Subscribe Defaults (can be managed dynamically via Admin Panel)
FORCE_SUB_ENABLED = _get_bool("FORCE_SUB_ENABLED", False)
_raw_fsub_channel = os.environ.get("FORCE_SUB_CHANNEL")
FORCE_SUB_CHANNEL = (_raw_fsub_channel.strip() if _raw_fsub_channel is not None else CHANNEL_USERNAME) or None
_raw_fsub_link = os.environ.get("FORCE_SUB_INVITE_LINK")
if _raw_fsub_link is not None:
    FORCE_SUB_INVITE_LINK = _raw_fsub_link.strip() or None
elif (
    CHANNEL_USERNAME
    and FORCE_SUB_CHANNEL
    and FORCE_SUB_CHANNEL.lstrip("@").lower() == CHANNEL_USERNAME.lstrip("@").lower()
):
    FORCE_SUB_INVITE_LINK = CHANNEL_URL
else:
    FORCE_SUB_INVITE_LINK = None

# Auto-Delete Files Defaults (can be managed dynamically via Admin Panel)
AUTO_DELETE_ENABLED = _get_bool("AUTO_DELETE_ENABLED", True)
AUTO_DELETE_TIME = _get_int("AUTO_DELETE_TIME", 43200)  # Default 12 hours for extracted files
USER_AUTO_DELETE_ENABLED = _get_bool("USER_AUTO_DELETE_ENABLED", True)
USER_AUTO_DELETE_TIME = _get_int("USER_AUTO_DELETE_TIME", 300)  # Default 5 minutes for user-sent files

# URL Shortener Verification Defaults (can be managed dynamically via Admin Panel)
SHORTENER_ENABLED = _get_bool("SHORTENER_ENABLED", False)
SHORTENER_URL = os.environ.get("SHORTENER_URL", "").strip() or None
SHORTENER_API = os.environ.get("SHORTENER_API", "").strip() or None
VERIFY_DURATION_SECONDS = _get_int("VERIFY_DURATION_SECONDS", 43200)  # Default 12 hours
VERIFY_TUTORIAL_URL = os.environ.get("VERIFY_TUTORIAL_URL", "").strip() or None

# Anti-Bypass Settings (can be managed dynamically via Admin Panel)
ANTI_BYPASS_ENABLED = _get_bool("ANTI_BYPASS_ENABLED", True)
MIN_VERIFY_SECONDS = _get_int("MIN_VERIFY_SECONDS", 25)
MAX_BYPASS_STRIKES = _get_int("MAX_BYPASS_STRIKES", 5)


def get_config_errors() -> list[str]:
    """Return human-readable validation errors for required startup settings."""
    errors = list(_CONFIG_ERRORS)
    if API_ID <= 0 and not any(e.startswith("API_ID ") for e in errors):
        errors.append("API_ID is missing or invalid (must be a positive integer).")
    if not API_HASH:
        errors.append("API_HASH is missing.")
    elif any(ch.isspace() for ch in API_HASH):
        errors.append("API_HASH must not contain whitespace.")
    if not BOT_TOKEN:
        errors.append("BOT_TOKEN is missing.")
    else:
        token_id, token_sep, token_secret = BOT_TOKEN.partition(":")
        if any(ch.isspace() for ch in BOT_TOKEN) or not token_sep or not token_id or not token_secret:
            errors.append("BOT_TOKEN appears invalid (expected '<id>:<secret>' with no whitespace).")
    if not MONGO_URI:
        errors.append("MONGO_URI is missing.")
    elif not MONGO_URI.startswith(("mongodb://", "mongodb+srv://")):
        errors.append("MONGO_URI must start with 'mongodb://' or 'mongodb+srv://'.")
    elif any(ch.isspace() for ch in MONGO_URI):
        errors.append("MONGO_URI must not contain whitespace.")
    if any(ch in DATABASE_NAME for ch in _INVALID_DB_NAME_CHARS):
        errors.append(
            f"DATABASE_NAME contains invalid characters for MongoDB: {DATABASE_NAME!r}."
        )
    try:
        import pytz
        pytz.timezone(TIMEZONE)
    except Exception:
        errors.append(f"TIMEZONE is invalid: {TIMEZONE!r}.")
    if not (0 <= MAX_FILE_SIZE_MB <= 2000):
        errors.append("MAX_FILE_SIZE_MB must be between 0 and 2000 (0 = unlimited up to Telegram max).")
    if FREE_DAILY_LIMIT < -1:
        errors.append("FREE_DAILY_LIMIT must be >= -1 (-1 = unlimited, 0 = disabled).")
    if FREE_COOLDOWN_SECONDS < 0:
        errors.append("FREE_COOLDOWN_SECONDS must be >= 0.")
    if PREMIUM_DEFAULT_DAYS < 1:
        errors.append("PREMIUM_DEFAULT_DAYS must be >= 1.")
    if AUTO_DELETE_TIME < 0:
        errors.append("AUTO_DELETE_TIME must be >= 0.")
    if USER_AUTO_DELETE_TIME < 0:
        errors.append("USER_AUTO_DELETE_TIME must be >= 0.")
    if VERIFY_DURATION_SECONDS < 0:
        errors.append("VERIFY_DURATION_SECONDS must be >= 0.")
    if MIN_VERIFY_SECONDS < 0:
        errors.append("MIN_VERIFY_SECONDS must be >= 0.")
    if MAX_BYPASS_STRIKES < 1:
        errors.append("MAX_BYPASS_STRIKES must be >= 1.")
    if SPLIT_FREE_DAILY_LIMIT < -1:
        errors.append("SPLIT_FREE_DAILY_LIMIT must be >= -1 (-1 = unlimited, 0 = disabled).")
    if SPLIT_FREE_MAX_TOTAL_MB < 0:
        errors.append("SPLIT_FREE_MAX_TOTAL_MB must be >= 0 (0 = unlimited).")
    if SPLIT_PREMIUM_MAX_TOTAL_MB < 0:
        errors.append("SPLIT_PREMIUM_MAX_TOTAL_MB must be >= 0 (0 = unlimited).")
    if SPLIT_MAX_PARTS != 0 and SPLIT_MAX_PARTS < 2:
        errors.append("SPLIT_MAX_PARTS must be 0 (unlimited) or >= 2.")
    if SPLIT_QUEUE_TIMEOUT_SECONDS < 0:
        errors.append("SPLIT_QUEUE_TIMEOUT_SECONDS must be >= 0 (0 = never expire).")
    if MAX_CONCURRENT_TASKS < 0:
        errors.append("MAX_CONCURRENT_TASKS must be >= 0 (0 = unlimited).")
    if not (10 <= AUTO_SPLIT_CHUNK_MB <= 2000):
        errors.append("AUTO_SPLIT_CHUNK_MB must be between 10 and 2000.")
    return errors
