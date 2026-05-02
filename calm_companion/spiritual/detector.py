import re

THEME_KEYWORDS: dict[str, list[str]] = {
    "anxiety": [
        "anxious",
        "anxiety",
        "worried",
        "worry",
        "panic",
        "nervous",
        "stress",
        "stressed",
        "overwhelm",
    ],
    "grief": [
        "grief",
        "grieve",
        "loss",
        "died",
        "death",
        "mourning",
        "funeral",
    ],
    "hope": [
        "hope",
        "hopeless",
        "despair",
        "future",
        "meaning",
        "purpose",
    ],
    "anger": [
        "angry",
        "anger",
        "rage",
        "furious",
        "resent",
        "bitter",
    ],
    "loneliness": [
        "lonely",
        "alone",
        "isolated",
        "isolation",
        "no one",
    ],
    "fear": [
        "afraid",
        "fear",
        "scared",
        "terror",
        "frightened",
    ],
    "forgiveness": [
        "forgive",
        "forgiveness",
        "guilt",
        "sorry",
        "regret",
    ],
    "gratitude": [
        "grateful",
        "gratitude",
        "thankful",
        "blessing",
    ],
}

DEFAULT_THEME = "hope"


def detect_theme(message: str) -> str:
    lowered = message.lower()
    words = set(re.findall(r"[a-z']+", lowered))

    best_theme = DEFAULT_THEME
    best_score = 0

    for theme, keywords in THEME_KEYWORDS.items():
        score = 0
        for kw in keywords:
            if " " in kw:
                if kw in lowered:
                    score += 2
            elif kw in words or kw in lowered:
                score += 1
        if score > best_score:
            best_score = score
            best_theme = theme

    return best_theme
