"""Blend sentiment from journal, worksheets, and spiritual chat for routing (music, worksheet picks)."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Any

from sqlalchemy import desc
from sqlalchemy.orm import Session, joinedload

from app.models.journal import JournalEntry
from app.models.worksheet import WorksheetSubmission, WorksheetTemplate
from app.services.sentiment import analyze_sentiment
from app.spiritual.db_models import SpiritualChatLog

# Latest signal per channel; weights re-normalized if a channel is missing.
_W_JOURNAL = 0.45
_W_WORKSHEET = 0.35
_W_SPIRITUAL = 0.2


def answers_to_text(answers: dict[str, Any] | None) -> str:
    parts: list[str] = []
    for _k, v in sorted((answers or {}).items(), key=lambda x: str(x[0])):
        if v is None:
            continue
        if isinstance(v, (dict, list)):
            s = str(v).strip()
        else:
            s = str(v).strip()
        if s:
            parts.append(s)
    return "\n".join(parts)


def submission_sentiment(sub: WorksheetSubmission) -> tuple[float, str, dict[str, float]]:
    if (
        sub.polarity is not None
        and sub.primary_emotion
        and sub.emotions is not None
        and isinstance(sub.emotions, dict)
    ):
        return float(sub.polarity), sub.primary_emotion, dict(sub.emotions)
    return analyze_sentiment(answers_to_text(sub.answers if isinstance(sub.answers, dict) else {}) or "neutral")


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
    latest_ws = (
        db.query(WorksheetSubmission)
        .options(joinedload(WorksheetSubmission.template))
        .filter(WorksheetSubmission.user_id == user_id)
        .order_by(desc(WorksheetSubmission.created_at))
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
    if latest_ws:
        pol, prim, emo = submission_sentiment(latest_ws)
        slug = latest_ws.template.slug if latest_ws.template else "?"
        raw.append(
            (
                pol,
                prim,
                emo,
                _W_WORKSHEET,
                "worksheet",
                latest_ws.id,
                f"Latest worksheet ({slug})",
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


def rank_worksheet_slugs(primary_emotion: str, polarity: float) -> list[tuple[str, str]]:
    """Return (slug, human reason) in priority order for known seed templates."""
    pe = primary_emotion.lower().strip()

    if pe in ("joy", "calm") and polarity > 0.05:
        return [
            ("gratitude-journal", "Uplifted tone — gratitude practice fits well."),
            ("breathing-check-in", "Optional short grounding to stay regulated."),
            ("cbt-thought-record", "If you want to capture a specific situation in depth."),
        ]

    if pe in ("fear", "stress", "anxiety") or polarity < -0.15:
        return [
            ("breathing-check-in", "Stress or anxiety signal — start with grounding."),
            ("cbt-thought-record", "Then map thoughts and evidence when you are ready."),
            ("gratitude-journal", "Light counterbalance once you feel steadier."),
        ]

    if pe in ("sadness", "grief", "loneliness", "guilt"):
        return [
            ("cbt-thought-record", "Heavy mood — structured reflection can help."),
            ("breathing-check-in", "Pair with slow breathing for nervous system support."),
            ("gratitude-journal", "Small positives when you feel up to it."),
        ]

    if pe == "anger":
        return [
            ("cbt-thought-record", "Channel intensity into thought records and evidence."),
            ("breathing-check-in", "Cool-down breathing before revisiting the situation."),
            ("gratitude-journal", "Optional — when anger has eased."),
        ]

    return [
        ("breathing-check-in", "Balanced state — maintenance grounding."),
        ("gratitude-journal", "Keep perspective with brief gratitude."),
        ("cbt-thought-record", "For any sticky thought patterns."),
    ]


def resolve_worksheet_suggestions(
    db: Session, primary_emotion: str, polarity: float
) -> list[tuple[WorksheetTemplate, str]]:
    ranked = rank_worksheet_slugs(primary_emotion, polarity)
    out: list[tuple[WorksheetTemplate, str]] = []
    seen: set[str] = set()
    for slug, reason in ranked:
        if slug in seen:
            continue
        t = db.query(WorksheetTemplate).filter(WorksheetTemplate.slug == slug).first()
        if t:
            out.append((t, reason))
            seen.add(slug)
    return out
