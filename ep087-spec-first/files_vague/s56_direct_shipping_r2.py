"""Parcel shipping cost calculation.

WARNING: all tariff values below are placeholders, not a real price list.

Rules:
  * Price is set by destination zone and weight band (upper limits inclusive).
  * Express multiplies the standard price, rounding up to a whole penny.
  * Weight must be from 1 g to MAX_WEIGHT_G inclusive.
  * Countries are two-letter ISO codes (case and outer spaces are ignored).
"""

MAX_WEIGHT_G = 30_000

# Upper limit of each weight band, in grams.
WEIGHT_BANDS_G = (1_000, 2_000, 5_000, 10_000, 20_000, MAX_WEIGHT_G)

# Standard price in pence for each weight band, by zone.
ZONE_PRICES_PENCE = {
    "UK": (350, 450, 650, 900, 1400, 1900),
    "EUROPE": (900, 1200, 1700, 2500, 3900, 5200),
    "WORLD": (1500, 2200, 3400, 5200, 8500, 11800),
}

COUNTRY_ZONES = {
    "GB": "UK",
    **dict.fromkeys(
        ("AT", "BE", "CH", "DE", "DK", "ES", "FI", "FR", "IE", "IT",
         "NL", "NO", "PL", "PT", "SE"),
        "EUROPE",
    ),
    **dict.fromkeys(
        ("AU", "BR", "CA", "CN", "IN", "JP", "NZ", "US", "ZA"),
        "WORLD",
    ),
}

# Express costs this percentage of the standard price.
EXPRESS_PERCENT = 150


def ship_cost(weight_g: int, country: str, express: bool = False) -> int:
    """Return the cost of shipping a parcel, in integer pence.

    Raises:
        TypeError: if an argument has the wrong type.
        ValueError: if the weight is not positive or exceeds the limit,
            or the country is not served.
    """
    if not isinstance(weight_g, int) or isinstance(weight_g, bool):
        raise TypeError("weight_g must be an int")
    if not isinstance(country, str):
        raise TypeError("country must be a str")
    if not isinstance(express, bool):
        raise TypeError("express must be a bool")
    if weight_g <= 0:
        raise ValueError("weight_g must be positive")
    if weight_g > MAX_WEIGHT_G:
        raise ValueError(f"weight_g exceeds the {MAX_WEIGHT_G} g limit")

    zone = COUNTRY_ZONES.get(country.strip().upper())
    if zone is None:
        raise ValueError(f"unsupported country: {country!r}")

    band = next(i for i, limit in enumerate(WEIGHT_BANDS_G) if weight_g <= limit)
    price = ZONE_PRICES_PENCE[zone][band]

    if express:
        # Integer ceiling division avoids floating-point rounding.
        price = (price * EXPRESS_PERCENT + 99) // 100
    return price
