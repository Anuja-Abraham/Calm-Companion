from calm_companion.core.gemini import generate_response


def explain_verses(
    theme: str,
    teachings_block: str,
    *,
    user_message: str,
    prior_context_block: str = "",
) -> str:
    prompt = f"""
You are a spiritual guide. Write in clear, plain text only (no markdown headings with #).

Detected theme for this message: {theme}
User's new message: "{user_message}"

{prior_context_block}

TRADITIONS AND VERSES (use only these citations; never invent book/chapter/verse):
{teachings_block}

OUTPUT FORMAT — follow this structure exactly, with a blank line between each numbered part:

1) Opening
Two or three short sentences. Acknowledge what they shared and name the theme gently.

2) Teachings
For each tradition above that includes a "Citation" line (not the "No verse in the library" case), write one subsection in this fixed order: Bhagavad Gita first, then Christian Bible, then Quran.
Each subsection must be exactly two lines:
  First line: start with an em dash and a space, then repeat the full Citation line verbatim from above (book, chapter or surah, verse or ayah).
  Second line: your reflection in 2–4 sentences. If you quote or closely paraphrase the verse, the citation line must appear immediately above that reflection in this subsection.

Skip any tradition that has no verse in the library.

3) Closing
One short paragraph: warm, inclusive closing. Do not rank traditions or say one is truer than another.

Style: calm, simple, respectful. Use normal paragraph breaks so the text is easy to read on a phone.
"""
    return generate_response(prompt)
