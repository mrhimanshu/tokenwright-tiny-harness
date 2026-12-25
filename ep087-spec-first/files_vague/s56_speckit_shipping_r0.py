"""Shipping prices for the parcel service, in integer pence."""

_MAX_WEIGHT_G = 30_000
_BASE_PRICE = 350
_BASE_WEIGHT_G = 1_000
_STEP_PRICE = 100
_STEP_WEIGHT_G = 500

_EU_CODES = frozenset({"FR", "DE", "ES", "IT", "NL", "IE"})
_UK_MULTIPLIER = 1
_EU_MULTIPLIER = 2
_OTHER_MULTIPLIER = 3


def ship_cost(weight_g: int, country: str, express: bool = False) -> int:
    """Return the price of shipping a parcel, in pence.

    The GB standard price is 350p up to 1000 g, plus 100p for each started
    500 g above that. FR, DE, ES, IT, NL and IE cost double, and every other
    country costs triple. Express is available only for GB and costs 150% of
    the standard price, rounded up to the penny.

    Args:
        weight_g: Parcel weight in grams, from 1 to 30000 inclusive.
        country: Two-letter country code, in any letter case.
        express: Whether to use express delivery.

    Raises:
        TypeError: If an argument has the wrong type.
        ValueError: If the weight is out of range, the country code is
            malformed, or express is requested outside GB.
    """
    if not isinstance(weight_g, int) or isinstance(weight_g, bool):
        raise TypeError("weight_g must be an integer")
    if not isinstance(country, str):
        raise TypeError("country must be a string")
    if not isinstance(express, bool):
        raise TypeError("express must be a boolean")

    if not 1 <= weight_g <= _MAX_WEIGHT_G:
        raise ValueError(f"weight_g must be from 1 to {_MAX_WEIGHT_G}")
    # Check before upper(), which can turn some non-ASCII text into ASCII.
    if not (len(country) == 2 and country.isascii() and country.isalpha()):
        raise ValueError("country must be a two-letter code")

    code = country.upper()
    if express and code != "GB":
        raise ValueError("express delivery is available only for GB")

    extra_weight = max(0, weight_g - _BASE_WEIGHT_G)
    steps = (extra_weight + _STEP_WEIGHT_G - 1) // _STEP_WEIGHT_G
    uk_price = _BASE_PRICE + _STEP_PRICE * steps

    if express:
        # 150% of the standard price, rounded up without using floats.
        return (uk_price * 3 + 1) // 2

    if code == "GB":
        multiplier = _UK_MULTIPLIER
    elif code in _EU_CODES:
        multiplier = _EU_MULTIPLIER
    else:
        multiplier = _OTHER_MULTIPLIER
    return uk_price * multiplier
