from app.schemas.music import TrackOut

# Rule-based: mood + primary emotion + desired outcome → curated YouTube IDs (calming / mood-matched)
_PLAYLISTS: dict[tuple[str, str, str], list[TrackOut]] = {
    ("sad", "sadness", "calm"): [
        TrackOut(title="Weightless (Marconi Union)", youtube_id="UfcAVejslrU", note="ambient, often used in relaxation studies"),
        TrackOut(title="Spiegel im Spiegel", youtube_id="TwEDovPeIbc", note="minimal piano"),
    ],
    ("anxious", "fear", "calm"): [
        TrackOut(title="432 Hz calming tones", youtube_id="qynYKOGVU3U", note="gentle background"),
        TrackOut(title="Nature sounds + soft piano", youtube_id="77ZozuKr9gY", note="breathing pace"),
    ],
    ("angry", "anger", "calm"): [
        TrackOut(title="Low-tempo acoustic", youtube_id="RBumgq5yVrA", note="slow tempo"),
        TrackOut(title="Classical adagio", youtube_id="4Tr0pdjPdI8", note="Barber Adagio excerpt — use cautiously if very low mood"),
    ],
    ("happy", "joy", "energy"): [
        TrackOut(title="Upbeat instrumental", youtube_id="fLexgOxsuqQ", note="light groove"),
    ],
    ("neutral", "stress", "calm"): [
        TrackOut(title="Ambient study calm", youtube_id="WPni755-Krg", note="gentle focus"),
        TrackOut(title="Soft piano", youtube_id="y7e-GC6oGhg", note="slow unwind"),
    ],
    ("sad", "fear", "calm"): [
        TrackOut(title="Calm piano for anxiety", youtube_id="77ZozuKr9gY", note="slow tempo"),
        TrackOut(title="Peaceful strings", youtube_id="TwEDovPeIbc", note="minimal"),
    ],
    ("anxious", "stress", "focus"): [
        TrackOut(title="Low-tempo acoustic", youtube_id="RBumgq5yVrA", note="steady rhythm"),
        TrackOut(title="432 Hz calming tones", youtube_id="qynYKOGVU3U", note="background wash"),
    ],
}

_DEFAULT_TRACKS = [
    TrackOut(title="Gentle instrumental focus", youtube_id="WPni755-Krg", note="default calm"),
    TrackOut(title="Soft piano", youtube_id="y7e-GC6oGhg", note="default unwind"),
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


MOODS = sorted({k[0] for k in _PLAYLISTS} | {"neutral", "low", "stressed", "happy", "sad", "anxious", "angry"})
PRIMARIES = sorted(
    {k[1] for k in _PLAYLISTS}
    | {"neutral", "stress", "fear", "sadness", "anger", "joy", "loneliness", "grief", "guilt", "anxiety"}
)
OUTCOMES = sorted({k[2] for k in _PLAYLISTS} | {"calm", "energy", "focus", "sleep"})


def mood_params_from_sentiment(polarity: float, primary_emotion: str) -> tuple[str, str, str]:
    """Map polarity + primary emotion → inputs for recommend_tracks (journal, worksheets, spiritual, or blend)."""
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
