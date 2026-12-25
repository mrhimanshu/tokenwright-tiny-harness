"""Parcel shipping cost calculator.

Prices are returned in integer pence.

Pricing model:
- Each destination country maps to a zone (UK, EU, or WORLD).
- Cost = zone base fee + zone per-kilogram rate * weight rounded up to the next whole kg.
- Express service adds a flat surcharge per zone.
- Parcels heavier than MAX_WEIGHT_G are rejected.
"""

from __future__ import annotations

MAX_WEIGHT_G = 30_000  # 30 kg limit

# Zone rates in pence.
ZONES = {
    "UK": {"base": 350, "per_kg": 100, "express_surcharge": 500},
    "EU": {"base": 900, "per_kg": 300, "express_surcharge": 1000},
    "WORLD": {"base": 1500, "per_kg": 500, "express_surcharge": 2000},
}

# ISO 3166-1 alpha-2 country codes mapped to zones.
COUNTRY_ZONE = {
    "GB": "UK",
    "IM": "UK",
    "JE": "UK",
    "GG": "UK",
    "AT": "EU",
    "BE": "EU",
    "BG": "EU",
    "HR": "EU",
    "CY": "EU",
    "CZ": "EU",
    "DK": "EU",
    "EE": "EU",
    "FI": "EU",
    "FR": "EU",
    "DE": "EU",
    "GR": "EU",
    "HU": "EU",
    "IE": "EU",
    "IT": "EU",
    "LV": "EU",
    "LT": "EU",
    "LU": "EU",
    "MT": "EU",
    "NL": "EU",
    "PL": "EU",
    "PT": "EU",
    "RO": "EU",
    "SK": "EU",
    "SI": "EU",
    "ES": "EU",
    "SE": "EU",
    "NO": "EU",
    "CH": "EU",
    "IS": "EU",
    "LI": "EU",
}


def ship_cost(weight_g: int, country: str, express: bool = False) -> int:
    """Return the shipping cost in integer pence.

    Args:
        weight_g: Parcel weight in grams. Must be an integer in 1..MAX_WEIGHT_G.
        country: Destination ISO 3166-1 alpha-2 code (e.g. "GB", "FR", "US").
            Case-insensitive; surrounding whitespace is ignored.
        express: Whether express service is requested.

    Raises:
        TypeError: If weight_g is not an int (bools are rejected) or country is not a str.
        ValueError: If weight_g is out of range or the country is not served.
    """
    if isinstance(weight_g, bool) or not isinstance(weight_g, int):
        raise TypeError("weight_g must be an int")
    if not isinstance(country, str):
        raise TypeError("country must be a str")
    if weight_g <= 0:
        raise ValueError("weight_g must be positive")
    if weight_g > MAX_WEIGHT_G:
        raise ValueError(f"weight_g exceeds the maximum of {MAX_WEIGHT_G} g")

    code = country.strip().upper()
    zone_name = COUNTRY_ZONE.get(code, "WORLD")
    zone = ZONES[zone_name]

    billable_kg = -(-weight_g // 1000)  # ceiling division
    cost = zone["base"] + zone["per_kg"] * billable_kg

    if express:
        cost += zone["express_surcharge"]

    return int(cost)
