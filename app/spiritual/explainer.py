from app.core.gemini import generate_response


def explain_verses(
    theme: str,
    verses: dict[str, str],
    *,
    user_message: str,
    prior_context_block: str = "",
) -> str:
    prompt = f"""
You are a spiritual guide.

User is feeling: {theme}
User's new message: "{user_message}"

{prior_context_block}

Here are teachings:

Gita: {verses.get("gita")}
Bible: {verses.get("bible")}
Quran: {verses.get("quran")}

Explain in a calm, simple, human way. Be respectful of all traditions; do not claim one is superior.
"""
    return generate_response(prompt)
