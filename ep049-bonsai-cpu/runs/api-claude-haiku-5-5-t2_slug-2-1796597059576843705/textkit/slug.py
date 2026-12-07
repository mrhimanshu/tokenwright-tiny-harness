import re
import unicodedata


def slugify(text: str) -> str:
    """Turn a title into a URL slug. See tests/test_main.py for the rules."""
    # Fold accents to ASCII (e.g. "é" -> "e").
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")
    text = text.lower()
    # Apostrophes are dropped outright so "What's" becomes "whats".
    text = re.sub(r"['\u2019]", "", text)
    # Any other run of non-alphanumeric characters becomes a single hyphen.
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")
