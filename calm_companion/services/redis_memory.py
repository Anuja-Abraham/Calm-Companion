from __future__ import annotations

import json
import logging
from functools import lru_cache

from calm_companion.core.config import (
    REDIS_CHAT_MAX_MESSAGES,
    REDIS_CHAT_TTL_SECONDS,
    REDIS_SPIRITUAL_MAX_MESSAGES,
    REDIS_SPIRITUAL_TTL_SECONDS,
    REDIS_URL,
)

logger = logging.getLogger(__name__)
_redis_warned = False


@lru_cache(maxsize=1)
def _client():
    if not REDIS_URL:
        return None
    try:
        import redis

        return redis.Redis.from_url(
            REDIS_URL,
            encoding="utf-8",
            decode_responses=True,
            socket_timeout=0.25,
            socket_connect_timeout=0.25,
        )
    except Exception:
        return None


def _warn_once() -> None:
    global _redis_warned
    if _redis_warned:
        return
    _redis_warned = True
    logger.warning("redis_memory_unavailable; continuing without redis short-term memory")


def _trim_and_expire(key: str, *, max_messages: int, ttl_seconds: int) -> None:
    c = _client()
    if c is None:
        return
    c.ltrim(key, max(-max_messages, -1000), -1)
    c.expire(key, ttl_seconds)


def _load(key: str, *, limit: int) -> list[dict[str, str]]:
    c = _client()
    if c is None:
        return []
    try:
        rows = c.lrange(key, -max(limit, 1), -1)
        out: list[dict[str, str]] = []
        for r in rows:
            parsed = json.loads(r)
            role = str(parsed.get("role", "")).strip().lower()
            content = str(parsed.get("content", "")).strip()
            if not role or not content:
                continue
            out.append({"role": role, "content": content})
        return out
    except Exception:
        _warn_once()
        return []


def _append(
    key: str,
    messages: list[dict[str, str]],
    *,
    max_messages: int,
    ttl_seconds: int,
) -> None:
    c = _client()
    if c is None:
        return
    payload = []
    for m in messages:
        role = str(m.get("role", "")).strip().lower()
        content = str(m.get("content", "")).strip()
        if not role or not content:
            continue
        payload.append(json.dumps({"role": role, "content": content}, ensure_ascii=True))
    if not payload:
        return
    try:
        c.rpush(key, *payload)
        _trim_and_expire(key, max_messages=max_messages, ttl_seconds=ttl_seconds)
    except Exception:
        _warn_once()


def chat_thread_key(thread_id: str) -> str:
    return f"chat:thread:{thread_id}:turns"


def spiritual_user_key(user_id: str) -> str:
    return f"spiritual:user:{user_id}:turns"


def delete_chat_thread_turns(thread_id: str) -> None:
    c = _client()
    if c is None:
        return
    try:
        c.delete(chat_thread_key(thread_id))
    except Exception:
        _warn_once()


def delete_spiritual_turns(user_id: str) -> None:
    c = _client()
    if c is None:
        return
    try:
        c.delete(spiritual_user_key(user_id))
    except Exception:
        _warn_once()


def load_chat_turns(thread_id: str, *, limit: int = 24) -> list[dict[str, str]]:
    return _load(chat_thread_key(thread_id), limit=limit)


def append_chat_turns(thread_id: str, messages: list[dict[str, str]]) -> None:
    _append(
        chat_thread_key(thread_id),
        messages,
        max_messages=REDIS_CHAT_MAX_MESSAGES,
        ttl_seconds=REDIS_CHAT_TTL_SECONDS,
    )


def load_spiritual_turns(user_id: str, *, limit: int = 20) -> list[dict[str, str]]:
    return _load(spiritual_user_key(user_id), limit=limit)


def append_spiritual_turns(user_id: str, messages: list[dict[str, str]]) -> None:
    _append(
        spiritual_user_key(user_id),
        messages,
        max_messages=REDIS_SPIRITUAL_MAX_MESSAGES,
        ttl_seconds=REDIS_SPIRITUAL_TTL_SECONDS,
    )


def format_turns_block(messages: list[dict[str, str]], *, heading: str) -> str:
    if not messages:
        return ""
    lines: list[str] = []
    for m in messages:
        role = m.get("role", "")
        who = "User" if role == "user" else "Assistant"
        text = m.get("content", "").replace("\n", " ").strip()
        if len(text) > 600:
            text = text[:599] + "..."
        lines.append(f"{who}: {text}")
    if not lines:
        return ""
    return f"\n\n{heading}\n" + "\n".join(lines)
