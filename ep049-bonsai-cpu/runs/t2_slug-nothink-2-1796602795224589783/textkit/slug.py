import re
import unicodedata


def slugify(text: str) -> str:
    """Turn a title into a URL slug. See tests/test_main.py for the rules."""
    # Normalize accents (e.g. "Café" -> "Cafe")
    text = unicodedata.normalize("NFD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))

    # Lowercase
    text = text.lower()

    # Replace anything that isn't an alphanumeric character with a space
    # (except the apostrophe, which is dropped but does not create a word break)
    text = text.replace("'", "")
    text = re.sub(r"[^a-z0-9]+", " ", text)

    # Collapse consecutive spaces into one
    text = re.sub(r"\s+", " ", text)

    # Strip leading/trailing spaces
    text = text.strip()

    # Join words with hyphens
    return text.replace(" ", "-")
