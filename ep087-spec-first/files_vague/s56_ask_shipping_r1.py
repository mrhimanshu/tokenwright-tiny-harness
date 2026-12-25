"""Shipping cost calculation for the parcel service."""

_EU_COUNTRIES = frozenset({"FR", "DE", "ES", "IT", "NL", "IE"})

_MAX_WEIGHT_G = 30_000
_BASE_WEIGHT_G = 1_000
_BASE_PRICE_PENCE = 350
_STEP_WEIGHT_G = 500
_STEP_PRICE_PENCE = 100


def ship_cost(weight_g: int, country: str, express: bool = False) -> int:
    """Return the cost of shipping a parcel, in integer pence.

    Args:
        weight_g: Parcel weight in grams, from 1 to 30000 inclusive.
        country: Two-letter country code, case-insensitive. Surrounding
            whitespace is ignored.
        express: Whether to use express delivery (GB only).

    Raises:
        ValueError: If the weight is not an integer in the allowed range,
            the country is not a two-letter code, or express is requested
            for a destination other than GB.
    """
    # bool is a subclass of int, so it has to be rejected explicitly.
    if isinstance(weight_g, bool) or not isinstance(weight_g, int):
        raise ValueError(f"weight_g must be an integer, got {weight_g!r}")
    if not 0 < weight_g <= _MAX_WEIGHT_G:
        raise ValueError(
            f"weight_g must be between 1 and {_MAX_WEIGHT_G}, got {weight_g}"
        )

    if not isinstance(country, str):
        raise ValueError(f"country must be a string, got {country!r}")
    code = country.strip()
    if len(code) != 2 or not (code.isascii() and code.isalpha()):
        raise ValueError(f"country must be a two-letter code, got {country!r}")
    code = code.upper()

    if express and code != "GB":
        raise ValueError(f"express is only available for GB, not {code}")

    extra_weight_g = max(0, weight_g - _BASE_WEIGHT_G)
    # Ceiling division: every started step is charged in full.
    extra_steps = (extra_weight_g + _STEP_WEIGHT_G - 1) // _STEP_WEIGHT_G
    price = _BASE_PRICE_PENCE + extra_steps * _STEP_PRICE_PENCE

    if code in _EU_COUNTRIES:
        price *= 2
    elif code != "GB":
        price *= 3

    if express:
        # Add 50%, rounded up to the penny, using integer arithmetic only.
        price = (price * 3 + 1) // 2

    return price
