from calm_companion.schemas.music import TrackOut

# Rule-based: mood + primary emotion + desired outcome → curated YouTube IDs.
# Each youtube_id is checked for third-party iframe embed (no "playback on other websites disabled").
# Watch and YouTube Music links are derived in TrackOut; all play in-app via /embed/{id}.
_PLAYLISTS: dict[tuple[str, str, str], list[TrackOut]] = {
    ("sad", "sadness", "calm"): [
        TrackOut(
            title="Marconi Union — Weightless (official)",
            youtube_id="UfcAVejslrU",
            note="Ambient; widely used in relaxation contexts",
        ),
        TrackOut(
            title="Peder B. Helland — Calm Lights (piano, Soothing Relaxation)",
            youtube_id="48ywCEaG_DE",
            note="Short gentle piano improvisation",
        ),
    ],
    ("anxious", "fear", "calm"): [
        TrackOut(
            title="The Hidden Valley — ambient for stress relief (Soothing Relaxation)",
            youtube_id="2OEL4P1Rz04",
            note="Slow ambient pads",
        ),
        TrackOut(
            title="Rain on window with thunder — sleep / study ambience",
            youtube_id="mPZkdNFkNps",
            note="Steady rain; use lower volume if sound-sensitive",
        ),
    ],
    ("angry", "anger", "calm"): [
        TrackOut(
            title="California Coastal Calm — ocean ambient (One Blue Ocean)",
            youtube_id="rtmkaGzGMMc",
            note="Slow visuals + downtempo ambient",
        ),
        TrackOut(
            title="Peder B. Helland — A New Beginning (Soothing Relaxation)",
            youtube_id="4c7W97Ulo6Y",
            note="Soft piano and pads",
        ),
    ],
    ("happy", "joy", "energy"): [
        TrackOut(
            title="Synthwave radio — beats to chill / game to",
            youtube_id="4xDzrJKXOOY",
            note="Upbeat but smooth; good light energy",
        ),
        TrackOut(
            title="Best of lofi hip hop 2021 — beats to relax/study to",
            youtube_id="n61ULEU7CO0",
            note="Long mix; mellow groove",
        ),
    ],
    ("neutral", "stress", "calm"): [
        TrackOut(
            title="Study music — alpha waves / focus concentration",
            youtube_id="WPni755-Krg",
            note="Gentle background for focus",
        ),
        TrackOut(
            title="Peder B. Helland — Today (piano improvisation, Soothing Relaxation)",
            youtube_id="sIvmtSzYJ0U",
            note="Short calm piano",
        ),
    ],
    ("sad", "fear", "calm"): [
        TrackOut(
            title="Rain on window with thunder — sleep / study ambience",
            youtube_id="mPZkdNFkNps",
            note="Grounding soundscape",
        ),
        TrackOut(
            title="The Hidden Valley — ambient for stress relief (Soothing Relaxation)",
            youtube_id="2OEL4P1Rz04",
            note="Slow ambient release",
        ),
    ],
    ("anxious", "stress", "focus"): [
        TrackOut(
            title="1 A.M Study Session — lofi hip hop",
            youtube_id="lTRiuFIWV54",
            note="Steady lofi for reading or work",
        ),
        TrackOut(
            title="White noise — black screen (sleep / study / focus)",
            youtube_id="nMfPqeZjc2c",
            note="Neutral wash; long runtime",
        ),
    ],
}

_DEFAULT_TRACKS = [
    TrackOut(
        title="Study music — alpha waves / focus concentration",
        youtube_id="WPni755-Krg",
        note="Default calm focus",
    ),
    TrackOut(
        title="Peder B. Helland — Calm Lights (piano, Soothing Relaxation)",
        youtube_id="48ywCEaG_DE",
        note="Default soft piano",
    ),
]


def recommend_tracks(mood: str, primary: str, desired_outcome: str) -> list[TrackOut]:
    key = (mood.lower(), primary.lower(), desired_outcome.lower())
    if key in _PLAYLISTS:
        return _PLAYLISTS[key]
    # partial match on mood + outcome
    for (m, p, o), tracks in _PLAYLISTS.items():
        if m == mood.lower() and o == desired_outcome.lower():
            return tracks
    return list(_DEFAULT_TRACKS)


def with_silence_slots(tracks: list[TrackOut], slot_seconds: int = 75) -> list[TrackOut]:
    """Insert stillness rows (no YouTube id) between music tracks and after the last track."""
    if not tracks:
        return tracks
    sec = max(30, min(int(slot_seconds or 75), 300))
    silence = TrackOut(
        title=f"Stillness · {sec}s",
        youtube_id="",
        note="No commentary—stay with your breath. Completing this slot counts as stillness time.",
        kind="silence",
        silence_seconds=sec,
    )
    out: list[TrackOut] = []
    for i, t in enumerate(tracks):
        out.append(t)
        if i < len(tracks) - 1:
            out.append(silence)
    out.append(silence)
    return out


MOODS = sorted({k[0] for k in _PLAYLISTS} | {"neutral", "low", "stressed", "happy", "sad", "anxious", "angry"})
PRIMARIES = sorted(
    {k[1] for k in _PLAYLISTS}
    | {"neutral", "stress", "fear", "sadness", "anger", "joy", "loneliness", "grief", "guilt", "anxiety"}
)
OUTCOMES = sorted({k[2] for k in _PLAYLISTS} | {"calm", "energy", "focus", "sleep"})


def mood_params_from_sentiment(polarity: float, primary_emotion: str) -> tuple[str, str, str]:
    """Map polarity + primary emotion → inputs for recommend_tracks (journal, spiritual, or blend)."""
    pe = primary_emotion.lower().strip()
    if polarity < -0.2:
        mood = "sad"
    elif polarity > 0.2:
        mood = "happy"
    else:
        mood = "anxious" if pe in ("fear", "stress", "anxiety") else "neutral"

    known = {k[1] for k in _PLAYLISTS} | set(PRIMARIES)
    primary_for_music = pe if pe in known else "stress"
    if primary_for_music == "neutral":
        primary_for_music = "stress"

    outcome = "calm" if polarity <= 0.1 else "energy"
    return mood, primary_for_music, outcome


def mood_params_from_journal(polarity: float, primary_emotion: str) -> tuple[str, str, str]:
    """Backward-compatible alias for journal-stored sentiment."""
    return mood_params_from_sentiment(polarity, primary_emotion)
