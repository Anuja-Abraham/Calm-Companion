import logging
from dataclasses import dataclass

from calm_companion.schemas.crisis import CrisisResponse, Helpline

_logger = logging.getLogger(__name__)

# India-focused helplines (public crisis resources)
_DEFAULT_HELPLINES = [
    Helpline(
        name="iCall Psychosocial Helpline (TISS)",
        phone="9152987821",
        hours="Mon–Sat, 8 am–10 pm",
    ),
    Helpline(
        name="Vandrevala Foundation",
        phone="18602662345",
        hours="24x7",
    ),
    Helpline(
        name="KIRAN Mental Health (DISHA)",
        phone="18005999119",
        hours="24x7",
    ),
    Helpline(name="Emergency", phone="112", hours="Police emergency (India)"),
]

_HIGH_PATTERNS = [
    ("kill myself", "high"),
    ("killing myself", "high"),
    ("end my life", "high"),
    ("end life", "high"),
    ("want to die", "high"),
    ("wish i was dead", "high"),
    ("wish i were dead", "high"),
    ("suicide", "high"),
    ("suicidal", "high"),
    ("hang myself", "high"),
    ("jump off", "medium"),
    ("jump from", "medium"),
    ("cut myself", "medium"),
    ("hurt myself", "medium"),
    ("self harm", "medium"),
    ("self-harm", "medium"),
    ("no reason to live", "high"),
    ("better off dead", "high"),
    ("can't go on", "medium"),
    ("cant go on", "medium"),
    ("don't want to live", "high"),
    ("dont want to live", "high"),
    ("want to disappear", "medium"),
    ("feel worthless", "medium"),
    ("everyone would be better off without me", "high"),
]


@dataclass
class CrisisResult:
    risk: str
    message: str
    matched_keywords: list[str]


def assess_crisis(text: str) -> CrisisResult:
    lowered = text.lower()
    matched: list[str] = []
    max_severity = 0  # 0 low, 1 medium, 2 high

    for phrase, level in _HIGH_PATTERNS:
        if phrase in lowered:
            matched.append(phrase)
            if level == "high":
                max_severity = max(max_severity, 2)
            else:
                max_severity = max(max_severity, 1)

    if max_severity >= 2:
        risk = "high"
        message = (
            "It sounds like you may be in serious distress. You are not alone, and help is available "
            "right now. Please reach out to a helpline below or someone you trust. If you are in "
            "immediate danger, call emergency services."
        )
    elif max_severity == 1:
        risk = "medium"
        message = (
            "Your words suggest you may be hurting. Speaking with a trained counselor can help. "
            "Consider contacting a helpline below or a trusted person near you."
        )
    else:
        risk = "low"
        message = "No strong crisis indicators were detected. If you still feel unsafe, please reach out for support."

    return CrisisResult(risk=risk, message=message, matched_keywords=sorted(set(matched)))


def crisis_to_response(result: CrisisResult) -> CrisisResponse:
    return CrisisResponse(
        risk=result.risk,
        message=result.message,
        matched_keywords=result.matched_keywords,
        helplines=_DEFAULT_HELPLINES,
    )


def log_crisis_if_elevated(
    text: str | None,
    *,
    context: str,
    user_id: str | None = None,
) -> None:
    """
    Run the same keyword screen as user-facing flows used to expose; log only when not low.
    Does not return data to clients — use server logs / monitoring for follow-up.
    """
    t = (text or "").strip()
    if not t:
        return
    result = assess_crisis(t)
    if result.risk == "low":
        return
    kw = ",".join(result.matched_keywords[:16])
    _logger.warning(
        "crisis_screen_elevated risk=%s context=%s user=%s keywords=%s",
        result.risk,
        context,
        user_id or "anonymous",
        kw or "(phrase_match)",
    )
