import re
from collections import defaultdict

_EMOTION_KEYWORDS: dict[str, list[str]] = {
    "joy": ["happy", "joy", "excited", "great", "wonderful", "love", "grateful", "blessed"],
    "sadness": ["sad", "cry", "tears", "depressed", "down", "blue", "hopeless", "empty"],
    "anger": ["angry", "rage", "furious", "mad", "hate", "annoyed", "irritated"],
    "fear": ["afraid", "scared", "anxious", "anxiety", "panic", "worried", "nervous", "terror"],
    "stress": ["stress", "stressed", "overwhelm", "burnout", "pressure", "tense"],
    "grief": ["grief", "loss", "died", "death", "mourning", "miss them"],
    "loneliness": ["lonely", "alone", "isolated", "no one", "abandoned"],
    "guilt": ["guilt", "guilty", "ashamed", "regret", "sorry"],
    "calm": ["calm", "peace", "relaxed", "okay", "fine", "stable"],
}


def analyze_sentiment(text: str) -> tuple[float, str, dict[str, float]]:
    lowered = text.lower()
    words = set(re.findall(r"[a-z']+", lowered))

    emotion_scores: dict[str, float] = defaultdict(float)
    for emotion, keywords in _EMOTION_KEYWORDS.items():
        for kw in keywords:
            if " " in kw:
                if kw in lowered:
                    emotion_scores[emotion] += 2.0
            elif kw in words or kw in lowered:
                emotion_scores[emotion] += 1.0

    emotions = dict(emotion_scores)
    if not emotions:
        emotions = {"neutral": 1.0}
        primary = "neutral"
        polarity = 0.0
        return polarity, primary, emotions

    # Light heuristic: "masking" phrases with negative follow-up reduce false "calm/fine"
    masking = (
        "i'm fine",
        "im fine",
        "i am fine",
        "feeling fine",
        "i'm okay",
        "im okay",
        "i am okay",
    )
    negative_signals = (
        "but",
        "actually",
        "not really",
        "falling apart",
        "can't cope",
        "cant cope",
        "worthless",
        "numb",
        "empty inside",
        "hopeless",
    )
    if any(m in lowered for m in masking) and any(n in lowered for n in negative_signals):
        emotions["calm"] = max(0.0, emotions.get("calm", 0) - 1.5)
        emotions["sadness"] = emotions.get("sadness", 0) + 1.2
        emotions["fear"] = emotions.get("fear", 0) + 0.6

    primary = max(emotions, key=emotions.get)

    positive_hits = emotions.get("joy", 0) + emotions.get("calm", 0)
    negative_hits = (
        emotions.get("sadness", 0)
        + emotions.get("anger", 0)
        + emotions.get("fear", 0)
        + emotions.get("stress", 0)
        + emotions.get("grief", 0)
        + emotions.get("loneliness", 0)
        + emotions.get("guilt", 0)
    )
    total = positive_hits + negative_hits + 1e-6
    polarity = (positive_hits - negative_hits) / total
    polarity = max(-1.0, min(1.0, polarity))

    return polarity, primary, emotions
