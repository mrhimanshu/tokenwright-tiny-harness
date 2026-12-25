"""Parcel shipping cost calculator.

Prices are returned as integer pence.

Pricing model (all amounts in pence):
  * Each destination country belongs to a zone.
  * The first 500 g band costs the zone's base rate.
  * Each additional started 500 g band costs the zone's step rate.
  * Express delivery costs 1.5x the standard price, rounded up to the next penny.
  * Parcels heavier than MAX_WEIGHT_G are rejected.
"""

from __future__ import annotations

import math

MAX_WEIGHT_G = 30_000
BAND_G = 500

# zone -> (base price for first band, price per additional band)
ZONE_RATES = {
    1: (350, 60),     # domestic (GB)
    2: (950, 120),    # Europe
    3: (1600, 220),   # rest of world
}

COUNTRY_ZONES = {
    "GB": 1,
    "FR": 2, "DE": 2, "IE": 2, "ES": 2, "IT": 2, "NL": 2, "BE": 2,
    "PT": 2, "AT": 2, "SE": 2, "DK": 2, "FI": 2, "PL": 2, "CZ": 2,
    "US": 3, "CA": 3, "AU": 3, "NZ": 3, "JP": 3, "CN": 3, "IN": 3,
    "SG": 3, "ZA": 3, "BR": 3, "MX": 3, "AE": 3,
}


def ship_cost(weight_g: int, country: str, express: bool = False) -> int:
    """Return the shipping cost in integer pence.

    Raises:
        TypeError: if weight_g is not an int or country is not a str.
        ValueError: if weight is not positive, exceeds MAX_WEIGHT_G,
            or the country is unknown.
    """
    if isinstance(weight_g, bool) or not isinstance(weight_g, int):
        raise TypeError("weight_g must be an int (grams)")
    if not isinstance(country, str):
        raise TypeError("country must be a str")
    if weight_g <= 0:
        raise ValueError("weight_g must be positive")
    if weight_g > MAX_WEIGHT_G:
        raise ValueError(f"weight_g exceeds limit of {MAX_WEIGHT_G} g")

    code = country.strip().upper()
    zone = COUNTRY_ZONES.get(code)
    if zone is None:
        raise ValueError(f"unknown country: {country!r}")

    base, step = ZONE_RATES[zone]
    bands = math.ceil(weight_g / BAND_G)
    cost = base + (bands - 1) * step

    if express:
        # 1.5x, rounded up to the next penny, using integer arithmetic
        cost = -(-cost * 3 // 2)

    return int(cost)
