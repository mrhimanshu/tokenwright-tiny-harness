from math import ceil

_GB_CODES = {"GB", "UK", "UNITED KINGDOM", "GREAT BRITAIN"}
_EU_CODES = {
    "FR", "DE", "ES", "IT", "NL", "IE",
    "FRANCE", "GERMANY", "SPAIN", "ITALY",
    "NETHERLANDS", "THE NETHERLANDS", "IRELAND", "REPUBLIC OF IRELAND",
}

_MIN_CHARGE_GB_P = 350
_BAND_STEP_G = 500
_BAND_STEP_EXTRA_P = 100
_FIRST_BAND_MAX_G = 1000
_MAX_WEIGHT_G = 30000


def _zone_multiplier(country: str) -> int:
    if not isinstance(country, str):
        raise TypeError("country must be a string")
    key = " ".join(country.split()).upper()
    if not key:
        raise ValueError("country must not be empty")
    if key in _GB_CODES:
        return 1
    if key in _EU_CODES:
        return 2
    return 3


def ship_cost(weight_g: int, country: str, express: bool = False) -> int:
    """Return the shipping cost in pence.

    GB base: 350p for 1-1000 g, then +100p per started 500 g above 1000 g.
    EU (FR, DE, ES, IT, NL, IE): double the GB price.
    Everywhere else: triple the GB price.
    Express adds 50%, rounded up to the penny.
    Raises ValueError for weight <= 0 or weight > 30000 g.
    """
    if isinstance(weight_g, bool) or not isinstance(weight_g, int):
        raise TypeError("weight_g must be an int")
    if weight_g <= 0:
        raise ValueError("weight_g must be positive")
    if weight_g > _MAX_WEIGHT_G:
        raise ValueError(f"weight_g must not exceed {_MAX_WEIGHT_G} g")

    multiplier = _zone_multiplier(country)

    base = _MIN_CHARGE_GB_P
    if weight_g > _FIRST_BAND_MAX_G:
        extra = weight_g - _FIRST_BAND_MAX_G
        started_steps = (extra + _BAND_STEP_G - 1) // _BAND_STEP_G
        base += _BAND_STEP_EXTRA_P * started_steps

    price = base * multiplier

    if express:
        # price * 1.5, rounded up to the penny, in integer arithmetic
        price = -((-3 * price) // 2)

    return int(price)
