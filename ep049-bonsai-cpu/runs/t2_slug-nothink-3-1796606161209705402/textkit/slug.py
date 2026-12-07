import re
import unicodedata


def slugify(text: str) -> str:
    """Turn a title into a URL slug. See tests/test_main.py for the rules."""
    # Normalize accents so that accented characters become their base forms.
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))

    # Lowercase and replace anything that isn't a letter, digit, or space
    # with a hyphen (covers punctuation, apostrophes, etc.).
    text = re.sub(r"[^0-9a-z\s]", "-", text.lower())

    # Collapse runs of hyphens (and any leftover whitespace) into a single
    # hyphen.
    text = re.sub(r"[-\s]+", "-", text)

    # Convert any remaining dots (e.g. in "5.5") to hyphens.
    text = text.replace(".", "-")

    # Strip leading/trailing hyphens.
    return text.strip("-")
