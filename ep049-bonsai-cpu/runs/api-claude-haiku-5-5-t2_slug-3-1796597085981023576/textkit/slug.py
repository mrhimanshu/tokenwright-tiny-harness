import re
import unicodedata


def slugify(text: str) -> str:
    """Turn a title into a URL slug. See tests/test_main.py for the rules."""
    # Decompose accented characters and drop the combining marks ("é" -> "e").
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.lower()
    # Apostrophes are removed outright so "What's" -> "whats", not "what-s".
    text = re.sub(r"['\u2019]", "", text)
    # Any run of other non-alphanumeric characters becomes a single hyphen.
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")
