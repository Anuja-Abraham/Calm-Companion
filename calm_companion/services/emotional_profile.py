"""Blend sentiment from journal and spiritual chat for routing (e.g. music from profile)."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

from sqlalchemy import desc
from sqlalchemy.orm import Session

from calm_companion.models.journal import JournalEntry
from calm_companion.spiritual.db_models import SpiritualChatLog

# Latest signal per channel; weights re-normalized if a channel is missing.
_W_JOURNAL = 0.45
_W_SPIRITUAL = 0.2


@dataclass(frozen=True)
class SentimentSourceOut:
    kind: str
    ref_id: str | None
    polarity: float
    primary_emotion: str
    weight: float
    note: str


@dataclass(frozen=True)
class BlendedProfile:
    polarity: float
    primary_emotion: str
    emotions: dict[str, float]
    sources: tuple[SentimentSourceOut, ...]


def build_blended_profile(db: Session, user_id: str) -> BlendedProfile | None:
    latest_j = (
        db.query(JournalEntry)
        .filter(JournalEntry.user_id == user_id)
        .order_by(desc(JournalEntry.created_at))
        .first()
    )
    latest_sp = (
        db.query(SpiritualChatLog)
        .filter(SpiritualChatLog.user_id == user_id)
        .order_by(desc(SpiritualChatLog.created_at))
        .first()
    )

    raw: list[tuple[float, str, dict[str, float], float, str, str | None, str]] = []

    if latest_j:
        em = dict(latest_j.emotions) if isinstance(latest_j.emotions, dict) else {}
        raw.append(
            (
                float(latest_j.polarity),
                latest_j.primary_emotion,
                em,
                _W_JOURNAL,
                "journal",
                latest_j.id,
                "Latest journal entry",
            )
        )
    if latest_sp:
        em = dict(latest_sp.emotions) if isinstance(latest_sp.emotions, dict) else {}
        raw.append(
            (
                float(latest_sp.polarity),
                latest_sp.primary_emotion,
                em,
                _W_SPIRITUAL,
                "spiritual",
                latest_sp.id,
                f"Latest spiritual chat (theme: {latest_sp.theme})",
            )
        )

    if not raw:
        return None

    tw = sum(r[3] for r in raw)
    blended_pol = sum(r[0] * r[3] for r in raw) / tw

    merged: dict[str, float] = defaultdict(float)
    for _pol, _prim, emotions, w, _k, _rid, _note in raw:
        for k, v in emotions.items():
            merged[k] += float(v) * (w / tw)
    if not merged:
        merged_dict = {"neutral": 1.0}
        primary = "neutral"
    else:
        merged_dict = dict(merged)
        primary = max(merged_dict, key=merged_dict.get)

    sources: list[SentimentSourceOut] = []
    for pol, prim, emotions, w, kind, ref_id, note in raw:
        nw = w / tw
        sources.append(
            SentimentSourceOut(
                kind=kind,
                ref_id=ref_id,
                polarity=pol,
                primary_emotion=prim,
                weight=round(nw, 4),
                note=note,
            )
        )

    return BlendedProfile(
        polarity=round(blended_pol, 4),
        primary_emotion=primary,
        emotions={k: round(v, 4) for k, v in sorted(merged_dict.items(), key=lambda x: -x[1])},
        sources=tuple(sources),
    )
