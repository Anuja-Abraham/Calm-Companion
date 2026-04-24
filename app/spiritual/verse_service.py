from sqlalchemy.orm import Session

from app.spiritual.db_models import SpiritualVerse

RELIGION_KEYS = ("gita", "bible", "quran")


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
    return {
        k: (v.text if v else "(no verse in database for this theme)")
        for k, v in verses.items()
    }
