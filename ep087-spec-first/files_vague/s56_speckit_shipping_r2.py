"""Parcel shipping prices in integer pence.

ship_cost(weight_g, country, express=False) returns the price of one parcel.

Inputs:
    weight_g: integer weight in grams, from 1 to 30000 inclusive.
    country:  two-letter code (A-Z, any case). "UK" and "EU" are refused.
    express:  boolean. Express delivery is available for "GB" only.

Standard prices:
    GB:    350p up to 1000 g, plus 100p for each started 500 g above that.
    EU:    twice the GB price (FR, DE, ES, IT, NL, IE).
    Other: three times the GB price (every other accepted code).

Express price (GB only):
    The standard price plus 50%, rounded up to a whole penny.

Errors:
    TypeError:  an input has the wrong type (checked first).
    ValueError: a weight, country or express request cannot be priced.
"""

_MAX_WEIGHT_G = 30_000
_BASE_WEIGHT_G = 1_000
_BASE_PRICE_PENCE = 350
_STEP_WEIGHT_G = 500
_STEP_PRICE_PENCE = 100

_EU_CODES = frozenset({"FR", "DE", "ES", "IT", "NL", "IE"})
_REFUSED_CODES = frozenset({"UK", "EU"})

_GB_MULTIPLIER = 1
_EU_MULTIPLIER = 2
_OTHER_MULTIPLIER = 3


def ship_cost(weight_g: int, country: str, express: bool = False) -> int:
    """Return the price in pence of sending a parcel.

    See the module docstring for accepted inputs, prices and errors.
    """
    if isinstance(weight_g, bool) or not isinstance(weight_g, int):
        raise TypeError(
            f"weight_g must be an integer, not {type(weight_g).__name__}"
        )
    if not isinstance(country, str):
        raise TypeError(f"country must be a string, not {type(country).__name__}")
    if not isinstance(express, bool):
        raise TypeError(f"express must be a boolean, not {type(express).__name__}")

    if weight_g < 1:
        raise ValueError("weight_g is invalid: it must be at least 1 g")
    if weight_g > _MAX_WEIGHT_G:
        raise ValueError(
            f"weight_g exceeds the weight limit of {_MAX_WEIGHT_G} g"
        )

    # Check before upper-casing: some non-ASCII characters upper-case to A-Z.
    if len(country) != 2 or not country.isascii() or not country.isalpha():
        raise ValueError(f"country {country!r} is not a two-letter code")
    code = country.upper()
    if code in _REFUSED_CODES:
        raise ValueError(f"country {country!r} is not an accepted country code")
    if express and code != "GB":
        raise ValueError(f"express is only available for GB, not {country!r}")

    extra_weight_g = max(weight_g - _BASE_WEIGHT_G, 0)
    extra_steps = (extra_weight_g + _STEP_WEIGHT_G - 1) // _STEP_WEIGHT_G
    gb_price = _BASE_PRICE_PENCE + extra_steps * _STEP_PRICE_PENCE

    if express:
        # Plus 50%, rounded up, using integers only.
        return (gb_price * 3 + 1) // 2

    if code == "GB":
        multiplier = _GB_MULTIPLIER
    elif code in _EU_CODES:
        multiplier = _EU_MULTIPLIER
    else:
        multiplier = _OTHER_MULTIPLIER
    return gb_price * multiplier
