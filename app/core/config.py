import os

from dotenv import load_dotenv

load_dotenv()


def _get_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    return int(raw)


def _get_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./healme.db")
JWT_SECRET = os.getenv("JWT_SECRET", "change-me-in-production-use-long-random-secret")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_EXPIRE_MIN = _get_int("JWT_EXPIRE_MIN", 60 * 24)
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-flash-latest")
REDIS_URL = os.getenv("REDIS_URL", "").strip() or None
REDIS_CHAT_MAX_MESSAGES = _get_int("REDIS_CHAT_MAX_MESSAGES", 80)
REDIS_SPIRITUAL_MAX_MESSAGES = _get_int("REDIS_SPIRITUAL_MAX_MESSAGES", 60)
REDIS_CHAT_TTL_SECONDS = _get_int("REDIS_CHAT_TTL_SECONDS", 60 * 60 * 24 * 7)
REDIS_SPIRITUAL_TTL_SECONDS = _get_int("REDIS_SPIRITUAL_TTL_SECONDS", 60 * 60 * 24 * 14)

# CORS: comma-separated origins, or "*" for dev
ALLOW_ORIGINS_RAW = os.getenv("ALLOW_ORIGINS", "*").strip()


def cors_allow_origins() -> list[str]:
    if not ALLOW_ORIGINS_RAW or ALLOW_ORIGINS_RAW == "*":
        return ["*"]
    return [o.strip() for o in ALLOW_ORIGINS_RAW.split(",") if o.strip()]


# In-process rate limits (per IP). Disable with RATE_LIMIT_ENABLED=false
RATE_LIMIT_ENABLED = _get_bool("RATE_LIMIT_ENABLED", True)
RATE_LIMIT_AUTH_LOGIN_PER_MINUTE = _get_int("RATE_LIMIT_AUTH_LOGIN_PER_MINUTE", 30)
RATE_LIMIT_AUTH_REGISTER_PER_HOUR = _get_int("RATE_LIMIT_AUTH_REGISTER_PER_HOUR", 15)
RATE_LIMIT_SENTIMENT_PER_MINUTE = _get_int("RATE_LIMIT_SENTIMENT_PER_MINUTE", 60)
RATE_LIMIT_SPIRITUAL_PER_MINUTE = _get_int("RATE_LIMIT_SPIRITUAL_PER_MINUTE", 20)
RATE_LIMIT_MUSIC_PER_MINUTE = _get_int("RATE_LIMIT_MUSIC_PER_MINUTE", 60)
RATE_LIMIT_CHAT_PER_MINUTE = _get_int("RATE_LIMIT_CHAT_PER_MINUTE", 30)
RATE_LIMIT_WORKSHEET_AI_PER_MINUTE = _get_int("RATE_LIMIT_WORKSHEET_AI_PER_MINUTE", 15)
RATE_LIMIT_JOURNAL_PER_MINUTE = _get_int("RATE_LIMIT_JOURNAL_PER_MINUTE", 60)

# If true, run `alembic upgrade head` on startup instead of create_all (production-style)
RUN_MIGRATIONS_ON_STARTUP = _get_bool("RUN_MIGRATIONS_ON_STARTUP", False)
