import re
import unicodedata


def slugify(text: str) -> str:
    """Turn a title into a URL slug. See tests/test_main.py for the rules."""
    # Transliterate accented characters to their base forms.
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    # Lowercase.
    text = text.lower()
    # Replace any non-alphanumeric character with a space, but keep apostrophes.
    text = re.sub(r"[^a-z0-9']+", " ", text)
    # Drop apostrophes (e.g. "What's" -> "whats").
    text = text.replace("'", "")
    # Collapse multiple spaces and strip the edges.
    text = re.sub(r"\s+", " ", text).strip()
    # Join with hyphens.
    return text.replace(" ", "-")
