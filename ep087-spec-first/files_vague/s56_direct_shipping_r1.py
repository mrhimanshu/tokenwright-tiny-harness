"""Parcel shipping cost calculator.

WARNING: all prices, zones, weight bands, the weight limit and the express
surcharge are PLACEHOLDERS. Replace them with the real tariff.

Rules:
- Countries are two-letter ISO codes, case-insensitive ("UK" means "GB").
- Weight bands include their upper bound.
- Express adds a percentage to the standard price, rounded up to a whole penny.
- Invalid input raises TypeError (wrong type) or ValueError (bad value).
"""

MAX_WEIGHT_G = 30_000
EXPRESS_SURCHARGE_PERCENT = 50

# Upper bound of each weight band in grams, in ascending order.
WEIGHT_BANDS_G = (1_000, 2_000, 5_000, 10_000, 20_000, MAX_WEIGHT_G)

# Standard price in pence for each weight band, by zone.
PRICES_PENCE = {
    "domestic": (350, 450, 650, 950, 1_450, 1_950),
    "europe": (900, 1_200, 1_700, 2_500, 3_900, 5_200),
    "world": (1_500, 2_100, 3_200, 4_800, 7_500, 9_900),
}

# Only the countries listed here are served.
COUNTRY_ZONES = {
    "GB": "domestic",
    **dict.fromkeys(
        ("AT", "BE", "CH", "DE", "DK", "ES", "FI", "FR", "IE", "IT",
         "NL", "NO", "PL", "PT", "SE"),
        "europe",
    ),
    **dict.fromkeys(("AU", "CA", "CN", "IN", "JP", "NZ", "US", "ZA"), "world"),
}

COUNTRY_ALIASES = {"UK": "GB"}


def ship_cost(weight_g: int, country: str, express: bool = False) -> int:
    """Return the cost of shipping a parcel, in integer pence."""
    if isinstance(weight_g, bool) or not isinstance(weight_g, int):
        raise TypeError("weight_g must be an int")
    if not isinstance(country, str):
        raise TypeError("country must be a str")
    if not isinstance(express, bool):
        raise TypeError("express must be a bool")
    if weight_g <= 0:
        raise ValueError("weight_g must be positive")
    if weight_g > MAX_WEIGHT_G:
        raise ValueError(f"weight_g exceeds the limit of {MAX_WEIGHT_G} g")

    code = country.strip().upper()
    code = COUNTRY_ALIASES.get(code, code)
    if code not in COUNTRY_ZONES:
        raise ValueError(f"unsupported country: {country!r}")

    band = next(i for i, limit in enumerate(WEIGHT_BANDS_G) if weight_g <= limit)
    price = PRICES_PENCE[COUNTRY_ZONES[code]][band]

    if express:
        # Integer ceiling division avoids floating-point rounding errors.
        price = (price * (100 + EXPRESS_SURCHARGE_PERCENT) + 99) // 100

    return price
