from sqlalchemy.orm import Session

from calm_companion.spiritual.db_models import SpiritualVerse

RELIGION_KEYS = ("gita", "bible", "quran")

_TRADITION_HEADINGS = {
    "gita": "Bhagavad Gita (Hindu tradition)",
    "bible": "Christian Bible",
    "quran": "Quran (Islamic tradition)",
}


def _verse_phrase(verse: str) -> str:
    v = (verse or "").strip()
    if not v:
        return "verse (unspecified)"
    if "-" in v or "," in v:
        return f"verses {v}"
    return f"verse {v}"


def verse_human_reference(religion: str, book: str, chapter: str, verse: str) -> str:
    """Single line for UI and model output (chapter/surah + verse/ayah)."""
    ch = (chapter or "").strip()
    book = (book or "").strip()
    ay = (verse or "").strip()
    r = (religion or "").lower()
    if r == "quran":
        return f"{book}, surah {ch}, ayah {ay}" if ch and ay else f"{book}, surah {ch or '?'}"
    vp = _verse_phrase(verse)
    return f"{book}, chapter {ch}, {vp}" if ch else f"{book}, {vp}"


def format_teachings_for_prompt(verses: dict[str, SpiritualVerse | None]) -> str:
    """Structured block for the model: exact citations + verse text per tradition."""
    parts: list[str] = []
    for key in RELIGION_KEYS:
        heading = _TRADITION_HEADINGS.get(key, key)
        row = verses.get(key)
        if row and (row.text or "").strip():
            ref = verse_human_reference(key, row.book, row.chapter, row.verse)
            parts.append(f"[{heading}]")
            parts.append(f"Citation (use this exact line whenever you name this passage): {ref}")
            parts.append(f"Verse text: {row.text.strip()}")
        else:
            parts.append(f"[{heading}]")
            parts.append("(No verse in the library for this theme — skip this block; do not invent a reference.)")
        parts.append("")
    return "\n".join(parts).rstrip()


def fetch_verses_for_theme(db: Session, theme: str) -> dict[str, SpiritualVerse | None]:
    result: dict[str, SpiritualVerse | None] = {k: None for k in RELIGION_KEYS}
    for key in RELIGION_KEYS:
        row = (
            db.query(SpiritualVerse)
            .filter(
                SpiritualVerse.theme == theme,
                SpiritualVerse.religion == key,
            )
            .first()
        )
        result[key] = row
    return result


def verses_to_prompt_dict(verses: dict[str, SpiritualVerse | None]) -> dict[str, str]:
    """Legacy plain-text map; prefer format_teachings_for_prompt for spiritual chat."""
    return {
        k: (v.text if v else "(no verse in database for this theme)")
        for k, v in verses.items()
    }
