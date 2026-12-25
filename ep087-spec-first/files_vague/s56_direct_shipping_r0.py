"""Parcel shipping prices, in integer pence.

WARNING: the tariff below is illustrative, not a real price list.

Assumed rules:
  * Countries are ISO 3166-1 alpha-2 codes, case-insensitive ("UK" means "GB").
  * Weight bands include their upper limit (1000 g is in the first 1 kg band).
  * The maximum parcel weight is 30 kg, inclusive.
  * Express costs 50% more than standard, rounded up to the next penny.
  * Any well-formed code not listed is charged at the international rate.
    The code is not checked against the list of real countries.
"""

MAX_WEIGHT_G = 30_000

# Upper limit of each weight band, in grams.
_BANDS_G = (1_000, 2_000, 5_000, 10_000, 20_000, MAX_WEIGHT_G)

# Standard price in pence for each band, by zone.
_RATES = {
    "domestic": (350, 450, 650, 900, 1_400, 2_000),
    "europe": (900, 1_200, 1_700, 2_500, 3_800, 5_200),
    "international": (1_500, 2_100, 3_200, 4_800, 7_500, 10_500),
}

_DOMESTIC = frozenset({"GB"})
_EUROPE = frozenset(
    "AT BE BG CH CY CZ DE DK EE ES FI FR GR HR HU IE IS IT LI LT LU LV "
    "MT NL NO PL PT RO SE SI SK".split()
)

_EXPRESS_PERCENT = 150


def _zone(country: str) -> str:
    if not isinstance(country, str):
        raise TypeError("country must be a string")
    code = country.strip().upper()
    if len(code) != 2 or not (code.isascii() and code.isalpha()):
        raise ValueError(f"country must be a two-letter code, got {country!r}")
    if code == "UK":
        code = "GB"
    if code in _DOMESTIC:
        return "domestic"
    if code in _EUROPE:
        return "europe"
    return "international"


def ship_cost(weight_g: int, country: str, express: bool = False) -> int:
    """Return the price of sending a parcel, in pence.

    Raises TypeError for arguments of the wrong type, and ValueError for a
    weight outside 1..MAX_WEIGHT_G or a malformed country code.
    """
    if isinstance(weight_g, bool) or not isinstance(weight_g, int):
        raise TypeError("weight_g must be an integer number of grams")
    if not 0 < weight_g <= MAX_WEIGHT_G:
        raise ValueError(f"weight_g must be between 1 and {MAX_WEIGHT_G}")

    rates = _RATES[_zone(country)]
    price = next(rate for limit, rate in zip(_BANDS_G, rates) if weight_g <= limit)

    if express:
        # Integer ceiling division avoids floating-point rounding.
        price = (price * _EXPRESS_PERCENT + 99) // 100
    return price
