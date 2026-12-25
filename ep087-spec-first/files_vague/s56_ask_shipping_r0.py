"""Shipping cost calculation for the parcel service. All prices are in pence."""

MAX_WEIGHT_G = 30_000

_BASE_PRICE = 350
_BASE_WEIGHT_G = 1_000
_STEP_PRICE = 100
_STEP_WEIGHT_G = 500

_EU_COUNTRIES = frozenset({"FR", "DE", "ES", "IT", "NL", "IE"})
_EU_MULTIPLIER = 2
_REST_OF_WORLD_MULTIPLIER = 3


def ship_cost(weight_g: int, country: str, express: bool = False) -> int:
    """Return the cost of shipping a parcel, in pence.

    Args:
        weight_g: Parcel weight in grams, from 1 to 30000 inclusive.
        country: Two-letter destination code. Case and surrounding
            whitespace are ignored.
        express: Whether to use express delivery (GB only).

    Raises:
        ValueError: If the weight is zero, negative or over the limit,
            or if express is requested for a destination other than GB.
    """
    if weight_g <= 0:
        raise ValueError(f"weight must be positive, got {weight_g} g")
    if weight_g > MAX_WEIGHT_G:
        raise ValueError(
            f"weight {weight_g} g exceeds the limit of {MAX_WEIGHT_G} g"
        )

    code = country.strip().upper()
    if express and code != "GB":
        raise ValueError(f"express is only available for GB, not {country!r}")

    excess_g = max(0, weight_g - _BASE_WEIGHT_G)
    # Ceiling division: every started step is charged in full.
    steps = (excess_g + _STEP_WEIGHT_G - 1) // _STEP_WEIGHT_G
    price = _BASE_PRICE + steps * _STEP_PRICE

    if code in _EU_COUNTRIES:
        price *= _EU_MULTIPLIER
    elif code != "GB":
        price *= _REST_OF_WORLD_MULTIPLIER

    if express:
        # Add 50%, rounding up to the next penny using integer arithmetic.
        price = (price * 3 + 1) // 2

    return price
