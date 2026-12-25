"""Parcel shipping cost calculator.

All monetary values are integer pence.
"""

from __future__ import annotations

import math

MAX_WEIGHT_G = 30_000  # 30 kg parcel limit

# Zone rates in pence: base fee covers the first started kilogram,
# per_extra_kg is charged for each additional started kilogram.
ZONES = {
    "domestic": {"base": 350, "per_extra_kg": 100},
    "europe": {"base": 900, "per_extra_kg": 250},
    "world": {"base": 1500, "per_extra_kg": 400},
}

COUNTRY_ZONES = {
    # Domestic
    "GB": "domestic",
    # Europe
    "AT": "europe", "BE": "europe", "BG": "europe", "CH": "europe",
    "CY": "europe", "CZ": "europe", "DE": "europe", "DK": "europe",
    "EE": "europe", "ES": "europe", "FI": "europe", "FR": "europe",
    "GR": "europe", "HR": "europe", "HU": "europe", "IE": "europe",
    "IT": "europe", "LT": "europe", "LU": "europe", "LV": "europe",
    "MT": "europe", "NL": "europe", "NO": "europe", "PL": "europe",
    "PT": "europe", "RO": "europe", "SE": "europe", "SI": "europe",
    "SK": "europe",
    # Rest of world
    "US": "world", "CA": "world", "AU": "world", "NZ": "world",
    "JP": "world", "CN": "world", "IN": "world", "BR": "world",
    "ZA": "world", "SG": "world", "AE": "world", "KR": "world",
}

EXPRESS_NUMERATOR = 3
EXPRESS_DENOMINATOR = 2  # express costs 1.5x standard


def ship_cost(weight_g: int, country: str, express: bool = False) -> int:
    """Return the shipping cost in integer pence.

    Args:
        weight_g: Parcel weight in grams (1 to 30000 inclusive).
        country: ISO 3166-1 alpha-2 destination country code (e.g. "GB").
        express: If True, apply the express surcharge (1.5x).

    Raises:
        TypeError: If weight_g is not an int or country is not a str.
        ValueError: If weight is out of range or the country is unsupported.
    """
    if isinstance(weight_g, bool) or not isinstance(weight_g, int):
        raise TypeError("weight_g must be an int")
    if not isinstance(country, str):
        raise TypeError("country must be a str")
    if weight_g <= 0:
        raise ValueError("weight_g must be positive")
    if weight_g > MAX_WEIGHT_G:
        raise ValueError(f"weight_g exceeds maximum of {MAX_WEIGHT_G} g")

    code = country.strip().upper()
    zone_name = COUNTRY_ZONES.get(code)
    if zone_name is None:
        raise ValueError(f"unsupported country: {country!r}")

    rates = ZONES[zone_name]
    kgs = math.ceil(weight_g / 1000)  # started kilograms
    cost = rates["base"] + rates["per_extra_kg"] * (kgs - 1)

    if express:
        # Integer ceiling of cost * 1.5
        cost = -((-cost * EXPRESS_NUMERATOR) // EXPRESS_DENOMINATOR)

    return int(cost)
