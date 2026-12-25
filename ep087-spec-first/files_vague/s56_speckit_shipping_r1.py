"""Parcel shipping cost in integer pence.

Public interface: ship_cost(weight_g, country, express=False)
"""

_MAX_WEIGHT_G = 30_000

_BASE_PRICE_P = 350
_BASE_WEIGHT_G = 1_000
_STEP_WEIGHT_G = 500
_STEP_PRICE_P = 100

_EU_COUNTRIES = frozenset({"FR", "DE", "ES", "IT", "NL", "IE"})
_EU_MULTIPLIER = 2
_OTHER_MULTIPLIER = 3


def ship_cost(weight_g: int, country: str, express: bool = False) -> int:
    """Return the price of shipping a parcel, in pence.

    Args:
        weight_g: Parcel weight in grams, from 1 to 30000 inclusive.
        country: Two-letter country code in any case. Use "GB", not "UK".
        express: Request express delivery, which is available for GB only.

    Raises:
        TypeError: An argument has the wrong type.
        ValueError: The weight or country is invalid, or express was
            requested for a destination other than GB.
    """
    # bool is a subclass of int, so it has to be rejected explicitly.
    if isinstance(weight_g, bool) or not isinstance(weight_g, int):
        raise TypeError(f"weight_g must be an int, got {type(weight_g).__name__}")
    if not isinstance(country, str):
        raise TypeError(f"country must be a str, got {type(country).__name__}")
    if not isinstance(express, bool):
        raise TypeError(f"express must be a bool, got {type(express).__name__}")

    if weight_g <= 0:
        raise ValueError(f"weight_g must be greater than 0, got {weight_g}")
    if weight_g > _MAX_WEIGHT_G:
        raise ValueError(f"weight_g must be at most {_MAX_WEIGHT_G}, got {weight_g}")

    # Check before upper-casing, which can turn non-ASCII text into ASCII.
    if not (len(country) == 2 and country.isascii() and country.isalpha()):
        raise ValueError(f"country must be a two-letter code, got {country!r}")
    code = country.upper()
    if code == "UK":
        raise ValueError(f"country {country!r} is not accepted, use 'GB'")

    if express and code != "GB":
        raise ValueError(f"express is only available for GB, got {country!r}")

    excess_g = max(weight_g - _BASE_WEIGHT_G, 0)
    started_steps = (excess_g + _STEP_WEIGHT_G - 1) // _STEP_WEIGHT_G
    gb_price = _BASE_PRICE_P + _STEP_PRICE_P * started_steps

    if code == "GB":
        if express:
            # Add 50%, rounded up to the next penny, using integers only.
            return (gb_price * 3 + 1) // 2
        return gb_price
    if code in _EU_COUNTRIES:
        return gb_price * _EU_MULTIPLIER
    return gb_price * _OTHER_MULTIPLIER
