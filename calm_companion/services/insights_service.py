from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from calm_companion.models.journal import JournalEntry
from calm_companion.models.user import User

_ANXIETY_STRESS_EMOTIONS = {"anxiety", "stress", "fear", "panic"}
_POSITIVE_EMOTIONS = {"happy", "happiness", "joy", "gratitude", "calm", "hope"}


def _safe_avg(values: list[float]) -> float:
    if not values:
        return 0.0
    return sum(values) / len(values)


def _add_unique(items: list[str], text: str) -> None:
    if text not in items:
        items.append(text)


def generate_insights(db: Session, user: User) -> dict:
    cutoff = datetime.now(timezone.utc) - timedelta(days=7)
    rows = (
        db.query(JournalEntry)
        .filter(JournalEntry.user_id == user.id, JournalEntry.created_at >= cutoff)
        .order_by(JournalEntry.created_at.asc())
        .all()
    )
    if not rows:
        return {
            "summary": "No journal entries found in the last 7 days yet.",
            "avg_polarity": 0.0,
            "dominant_emotion": "neutral",
            "trend": "stable",
            "insights": [
                "Write one short journal note each day to unlock weekly insights.",
            ],
            "suggestions": [
                "Try journaling daily",
                "Describe one emotion and one event each day",
                "Review your wellness overview after 3 entries",
            ],
        }

    polarities = [float(r.polarity) for r in rows]
    avg_polarity = _safe_avg(polarities)

    primary_counts = Counter((r.primary_emotion or "neutral").lower() for r in rows)
    dominant_emotion = primary_counts.most_common(1)[0][0]

    recent = rows[-3:]
    previous = rows[:-3]
    recent_avg = _safe_avg([float(r.polarity) for r in recent])
    prev_avg = _safe_avg([float(r.polarity) for r in previous])

    if previous:
        if recent_avg < (prev_avg - 0.05):
            trend = "negative"
        elif recent_avg > (prev_avg + 0.05):
            trend = "positive"
        else:
            trend = "stable"
    else:
        if avg_polarity <= -0.15:
            trend = "negative"
        elif avg_polarity >= 0.15:
            trend = "positive"
        else:
            trend = "stable"

    anxiety_stress_hits = 0
    for r in rows:
        pe = (r.primary_emotion or "").lower()
        if pe in _ANXIETY_STRESS_EMOTIONS:
            anxiety_stress_hits += 1
        emo_map = r.emotions if isinstance(r.emotions, dict) else {}
        if float(emo_map.get("anxiety", 0) or 0) >= 1.0:
            anxiety_stress_hits += 1
        if float(emo_map.get("stress", 0) or 0) >= 1.0:
            anxiety_stress_hits += 1
    anxiety_stress_high = anxiety_stress_hits >= max(2, len(rows) // 2)

    happiness_seen = any((r.primary_emotion or "").lower() in _POSITIVE_EMOTIONS for r in rows)

    emotion_trend = "stable"
    if previous:
        dominant_recent = sum(1 for r in recent if (r.primary_emotion or "").lower() == dominant_emotion)
        dominant_prev = sum(1 for r in previous if (r.primary_emotion or "").lower() == dominant_emotion)
        recent_share = dominant_recent / max(len(recent), 1)
        prev_share = dominant_prev / max(len(previous), 1)
        if recent_share > prev_share + 0.1:
            emotion_trend = "increasing"
        elif recent_share < prev_share - 0.1:
            emotion_trend = "decreasing"

    insights: list[str] = []
    suggestions: list[str] = []

    if anxiety_stress_high:
        _add_unique(insights, "You experienced frequent anxiety or stress signals in recent entries.")
        _add_unique(suggestions, "Try a relaxation exercise")
        _add_unique(suggestions, "Listen to calming music")

    if trend == "negative":
        _add_unique(insights, "Your mood trend dropped compared to earlier entries this week.")
        _add_unique(suggestions, "Consider journaling daily")
        _add_unique(suggestions, "Try a short grounding routine before sleep")
    elif trend == "positive":
        _add_unique(insights, "Your recent entries show an improving emotional trend.")
        _add_unique(suggestions, "Keep your current routines consistent")
    else:
        _add_unique(insights, "Your mood trend stayed relatively stable this week.")
        _add_unique(suggestions, "Keep tracking your mood to spot patterns earlier")

    if happiness_seen:
        _add_unique(insights, "Positive emotions appeared in your entries, which is a good sign of resilience.")
        _add_unique(suggestions, "Continue noting moments of gratitude in your journal")

    if emotion_trend == "increasing":
        _add_unique(insights, f"The emotion “{dominant_emotion}” appeared more often in your latest entries.")
    elif emotion_trend == "decreasing":
        _add_unique(insights, f"The emotion “{dominant_emotion}” appeared less often in your latest entries.")

    if anxiety_stress_high and trend == "negative":
        summary = "Your anxiety and stress signals increased this week, and your mood trend moved downward."
    elif trend == "negative":
        summary = "Your mood trend has been leaning more negative this week."
    elif trend == "positive":
        summary = "Your emotional trend improved this week with more positive signals."
    else:
        summary = "Your emotional pattern was fairly stable this week."

    if not suggestions:
        suggestions = ["Try journaling daily", "Take one short calming break each day"]

    return {
        "summary": summary,
        "avg_polarity": round(avg_polarity, 3),
        "dominant_emotion": dominant_emotion,
        "trend": trend,
        "insights": insights,
        "suggestions": suggestions,
    }
