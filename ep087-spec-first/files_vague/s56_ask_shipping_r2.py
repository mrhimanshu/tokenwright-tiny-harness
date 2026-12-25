"""Shipping price calculation for the parcel service. All prices are in pence."""

MAX_WEIGHT_G = 30_000
BASE_WEIGHT_G = 1_000
STEP_WEIGHT_G = 500

EU_COUNTRIES = frozenset({"FR", "DE", "ES", "IT", "NL", "IE"})

# zone: (price up to BASE_WEIGHT_G, price per started STEP_WEIGHT_G above it)
RATES = {
    "UK": (350, 100),
    "EU": (700, 200),
    "WORLD": (1050, 300),
}


def _normalise_country(country: str) -> str:
    """Return an upper-case two-letter code, accepting "UK" as an alias for "GB"."""
    if not isinstance(country, str):
        raise TypeError("country must be a string")
    code = country.strip()
    # Check ASCII before upper-casing: some non-ASCII characters upper-case to ASCII.
    if len(code) != 2 or not code.isascii() or not code.isalpha():
        raise ValueError(f"country must be a two-letter code, got {country!r}")
    code = code.upper()
    return "GB" if code == "UK" else code


def ship_cost(weight_g: int, country: str, express: bool = False) -> int:
    """Return the price in pence of shipping a parcel.

    Args:
        weight_g: Parcel weight in whole grams, from 1 to 30000 inclusive.
        country: Two-letter destination code, case-insensitive. Surrounding
            whitespace is ignored and "UK" is treated as "GB".
        express: Whether to use express delivery (GB only).

    Raises:
        TypeError: If weight_g is not an integer or country is not a string.
        ValueError: If the weight is out of range, the country code is
            malformed, or express is requested for a destination other than GB.
    """
    # bool is a subclass of int, but True is not a meaningful weight.
    if not isinstance(weight_g, int) or isinstance(weight_g, bool):
        raise TypeError("weight_g must be an integer number of grams")
    if not 0 < weight_g <= MAX_WEIGHT_G:
        raise ValueError(f"weight_g must be from 1 to {MAX_WEIGHT_G}, got {weight_g}")

    code = _normalise_country(country)
    if express and code != "GB":
        raise ValueError("express delivery is only available for GB")

    if code == "GB":
        zone = "UK"
    elif code in EU_COUNTRIES:
        zone = "EU"
    else:
        zone = "WORLD"
    base_price, step_price = RATES[zone]

    excess_g = max(0, weight_g - BASE_WEIGHT_G)
    started_steps = (excess_g + STEP_WEIGHT_G - 1) // STEP_WEIGHT_G
    price = base_price + started_steps * step_price

    if express:
        # Add 50%, rounding up to the next penny, using integer arithmetic only.
        price = (price * 3 + 1) // 2

    return price
