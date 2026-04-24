from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from sqlalchemy import inspect
from sqlalchemy.orm import Session

from app.api import auth, chat, insights, journal, memory, music, sentiment, spiritual, worksheet_ai, worksheets
from app.core import config
from app.core.gemini import GeminiUpstreamError
from app.db.database import Base, SessionLocal, engine
from app.models import (  # noqa: F401
    ChatMessage,
    ChatThread,
    JournalEntry,
    User,
    UserMemory,
    WorksheetSubmission,
    WorksheetTemplate,
)
from app.middleware.rate_limit import RateLimitMiddleware, default_rules
from app.services.worksheet_seed import seed_worksheet_templates
from app.spiritual.db_models import SpiritualChatLog, SpiritualVerse  # noqa: F401

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


def ensure_user_name_column() -> None:
    """Backward-compatible schema patch for existing local DBs."""
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    if "users" not in tables:
        return
    cols = {c["name"] for c in inspector.get_columns("users")}
    if "name" in cols:
        return
    with engine.begin() as conn:
        conn.exec_driver_sql("ALTER TABLE users ADD COLUMN name VARCHAR(100)")


def seed_spiritual_verses(db: Session) -> None:
    if db.query(SpiritualVerse).first() is not None:
        return

    samples = [
        SpiritualVerse(
            theme="anxiety",
            religion="gita",
            book="Bhagavad Gita",
            chapter="6",
            verse="30",
            text="The yogi who sees Me in all beings and all beings in Me is never lost to Me, nor am I ever lost to them.",
        ),
        SpiritualVerse(
            theme="anxiety",
            religion="bible",
            book="Philippians",
            chapter="4",
            verse="6-7",
            text="Do not be anxious about anything, but in every situation, by prayer and petition, with thanksgiving, present your requests to God.",
        ),
        SpiritualVerse(
            theme="anxiety",
            religion="quran",
            book="Quran",
            chapter="2",
            verse="286",
            text="Allah does not burden a soul beyond that it can bear.",
        ),
        SpiritualVerse(
            theme="grief",
            religion="gita",
            book="Bhagavad Gita",
            chapter="2",
            verse="20",
            text="For the soul there is neither birth nor death. Nor, having once been, does it ever cease to be.",
        ),
        SpiritualVerse(
            theme="grief",
            religion="bible",
            book="Psalm",
            chapter="34",
            verse="18",
            text="The Lord is close to the brokenhearted and saves those who are crushed in spirit.",
        ),
        SpiritualVerse(
            theme="grief",
            religion="quran",
            book="Quran",
            chapter="2",
            verse="156",
            text="Who, when disaster strikes them, say, 'Indeed we belong to Allah, and indeed to Him we will return.'",
        ),
        SpiritualVerse(
            theme="hope",
            religion="gita",
            book="Bhagavad Gita",
            chapter="9",
            verse="22",
            text="To those who are constantly devoted and worship Me with love, I give the understanding by which they can come to Me.",
        ),
        SpiritualVerse(
            theme="hope",
            religion="bible",
            book="Romans",
            chapter="15",
            verse="13",
            text="May the God of hope fill you with all joy and peace as you trust in him.",
        ),
        SpiritualVerse(
            theme="hope",
            religion="quran",
            book="Quran",
            chapter="65",
            verse="3",
            text="And whoever relies upon Allah — then He is sufficient for him.",
        ),
        SpiritualVerse(
            theme="anger",
            religion="gita",
            book="Bhagavad Gita",
            chapter="16",
            verse="21",
            text="There are three gates to this destructive hell: lust, anger, and greed. Therefore one should abandon these three.",
        ),
        SpiritualVerse(
            theme="anger",
            religion="bible",
            book="Proverbs",
            chapter="15",
            verse="1",
            text="A gentle answer turns away wrath, but a harsh word stirs up anger.",
        ),
        SpiritualVerse(
            theme="anger",
            religion="quran",
            book="Quran",
            chapter="3",
            verse="134",
            text="Who restrain anger and who pardon the people — and Allah loves the doers of good.",
        ),
        SpiritualVerse(
            theme="loneliness",
            religion="gita",
            book="Bhagavad Gita",
            chapter="6",
            verse="30",
            text="The yogi who sees Me in all beings and all beings in Me is never lost to Me.",
        ),
        SpiritualVerse(
            theme="loneliness",
            religion="bible",
            book="Matthew",
            chapter="28",
            verse="20",
            text="Surely I am with you always, to the very end of the age.",
        ),
        SpiritualVerse(
            theme="loneliness",
            religion="quran",
            book="Quran",
            chapter="2",
            verse="186",
            text="I respond to the invocation of the supplicant when he calls upon Me.",
        ),
        SpiritualVerse(
            theme="fear",
            religion="gita",
            book="Bhagavad Gita",
            chapter="18",
            verse="66",
            text="Abandon all varieties of religion and just surrender unto Me. I shall deliver you from all sinful reactions; do not fear.",
        ),
        SpiritualVerse(
            theme="fear",
            religion="bible",
            book="Isaiah",
            chapter="41",
            verse="10",
            text="So do not fear, for I am with you; do not be dismayed, for I am your God.",
        ),
        SpiritualVerse(
            theme="fear",
            religion="quran",
            book="Quran",
            chapter="3",
            verse="173",
            text="Those to whom people said, 'Indeed, the people have gathered against you, so fear them.' But it increased them in faith, and they said, 'Sufficient for us is Allah.'",
        ),
        SpiritualVerse(
            theme="forgiveness",
            religion="gita",
            book="Bhagavad Gita",
            chapter="16",
            verse="3",
            text="Forgiveness, truthfulness, self-restraint, and compassion are divine qualities.",
        ),
        SpiritualVerse(
            theme="forgiveness",
            religion="bible",
            book="Ephesians",
            chapter="4",
            verse="32",
            text="Be kind and compassionate to one another, forgiving each other, just as in Christ God forgave you.",
        ),
        SpiritualVerse(
            theme="forgiveness",
            religion="quran",
            book="Quran",
            chapter="24",
            verse="22",
            text="Let them pardon and overlook. Would you not like that Allah should forgive you?",
        ),
        SpiritualVerse(
            theme="gratitude",
            religion="gita",
            book="Bhagavad Gita",
            chapter="4",
            verse="24",
            text="The offering of wisdom is superior to any material offering; all actions culminate in wisdom.",
        ),
        SpiritualVerse(
            theme="gratitude",
            religion="bible",
            book="1 Thessalonians",
            chapter="5",
            verse="18",
            text="Give thanks in all circumstances; for this is God's will for you in Christ Jesus.",
        ),
        SpiritualVerse(
            theme="gratitude",
            religion="quran",
            book="Quran",
            chapter="14",
            verse="7",
            text="If you are grateful, I will surely increase you in favor.",
        ),
    ]
    db.add_all(samples)
    db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    ensure_user_name_column()
    if config.RUN_MIGRATIONS_ON_STARTUP:
        from alembic import command
        from alembic.config import Config

        ini = STATIC_DIR.parent / "alembic.ini"
        if ini.is_file():
            command.upgrade(Config(str(ini)), "head")
    db = SessionLocal()
    try:
        seed_spiritual_verses(db)
        seed_worksheet_templates(db)
    finally:
        db.close()
    yield


app = FastAPI(title="HealMe", lifespan=lifespan)

app.add_middleware(
    RateLimitMiddleware,
    enabled=config.RATE_LIMIT_ENABLED,
    rules=default_rules(),
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.cors_allow_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(sentiment.router)
app.include_router(music.router)
app.include_router(chat.router)
app.include_router(memory.router)
app.include_router(journal.router)
app.include_router(insights.router)
app.include_router(worksheets.router)
app.include_router(worksheet_ai.router)
app.include_router(spiritual.router)


@app.get("/music/player", response_class=HTMLResponse, tags=["Music"])
def music_player_page():
    """Single-page YouTube embed player wired to POST /music/recommend."""
    path = STATIC_DIR / "music_player.html"
    if not path.is_file():
        return HTMLResponse("<p>music_player.html not found under /static.</p>", status_code=404)
    return HTMLResponse(path.read_text(encoding="utf-8"))


@app.get("/app", response_class=HTMLResponse, tags=["Frontend"])
def app_frontend_page():
    path = STATIC_DIR / "app.html"
    if not path.is_file():
        return HTMLResponse("<p>app.html not found under /static.</p>", status_code=404)
    return HTMLResponse(path.read_text(encoding="utf-8"))


@app.exception_handler(GeminiUpstreamError)
async def gemini_upstream_handler(_request: Request, exc: GeminiUpstreamError):
    payload: dict = {"detail": exc.detail}
    if exc.error_code:
        payload["error_code"] = exc.error_code
    return JSONResponse(status_code=exc.status_code, content=payload)


@app.get("/")
def root():
    return {
        "service": "HealMe",
        "docs": "/docs",
        "frontend": "/app",
        "auth": {"register": "POST /auth/register", "login": "POST /auth/login", "me": "GET /auth/me"},
        "chat": "POST /chat (thread + /memory; crisis screen server-side only), GET /chat/threads, GET /chat/threads/{id}/messages",
        "memory": "GET /memory, POST /memory (manual note), DELETE /memory/{id}",
        "sentiment": "POST /sentiment, GET /sentiment/profile (auth — blended journal + worksheets + spiritual)",
        "insights": "GET /insights (auth — 7-day emotional trends from journal history)",
        "journal": "POST /journal (auth; crisis screening server-side only), GET /journal/stats, GET /journal/{user_id}/stats, …",
        "worksheets": "see /docs",
        "music": {
            "player": "GET /music/player",
            "recommend": "POST /music/recommend (each track: youtube_id, youtube_watch_url, youtube_music_url)",
            "recommend_from_journal": "POST /music/recommend/from-journal (auth)",
            "recommend_from_profile": "POST /music/recommend/from-profile (auth — blended sentiment)",
            "genres": "GET /music/genres",
        },
        "worksheet_ai": "POST /worksheet-ai (auth)",
        "spiritual_chat": "POST /spiritual/chat (sentiment in JSON; optional Bearer saves log for profile)",
        "worksheet_suggestions": "GET /worksheets/suggestions (auth — ranked templates from blended sentiment)",
    }


@app.get("/health")
def health():
    return {"status": "ok"}
