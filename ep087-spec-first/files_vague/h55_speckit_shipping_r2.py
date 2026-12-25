"""Parcel shipping cost calculator.

Rate card (confirmed by the product owner):

* GB: 350p for weights 1-1000 g inclusive. Above 1000 g, add 100p for each
  started 500 g: ``350 + 100 * ceil((weight_g - 1000) / 500)``.
* EU (FR, DE, ES, IT, NL, IE): exactly 2x the GB price.
* Every other country (including IM, JE, GG): exactly 3x the GB price.
* ``"UK"`` is an alias for ``"GB"``.
* Express (GB only): GB standard price x 1.5, rounded up to the next penny.
  Express to any other country raises ``ValueError``.

All money is integer pence. Only the standard library is used.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

__all__ = ["RateCard", "DEFAULT_RATE_CARD", "ship_cost"]


@dataclass(frozen=True)
class RateCard:
    """Immutable rate card. All pricing rules read from here (FR-017)."""

    # GB pricing (spec: Clarifications, Rate card)
    gb_base_p: int = 350
    gb_increment_p: int = 100
    gb_flat_max_g: int = 1000
    band_g: int = 500

    # Weight limit (spec: FR-010)
    max_weight_g: int = 30000

    # Zone multipliers applied to the GB price (spec: FR-005)
    eu_multiplier: int = 2
    other_multiplier: int = 3

    # Zone membership (spec: FR-004, Clarifications)
    eu_countries: frozenset = frozenset({"FR", "DE", "ES", "IT", "NL", "IE"})

    # Country aliases resolved to GB (spec: FR-018)
    uk_aliases: frozenset = frozenset({"UK"})

    # Express multiplier as a fraction, rounded up (spec: FR-006)
    express_numerator: int = 3
    express_denominator: int = 2


DEFAULT_RATE_CARD = RateCard()

_COUNTRY_PATTERN = re.compile(r"[A-Z]{2}")


def _normalize_country(country: str, card: RateCard) -> str:
    """Trim, uppercase, and resolve aliases (FR-012, FR-018)."""
    code = country.strip().upper()
    if code in card.uk_aliases:
        return "GB"
    return code


def _validate(weight_g, country, express, card: RateCard) -> str:
    """Run input checks in the fixed order from plan D4.

    Returns the normalized country code. Raises TypeError or ValueError
    on the first failing check.
    """
    # 1. express must be a bool (FR-015)
    if not isinstance(express, bool):
        raise TypeError("express must be a bool")

    # 2. weight_g must be an int and not a bool (FR-011)
    if isinstance(weight_g, bool) or not isinstance(weight_g, int):
        raise TypeError("weight_g must be an int (grams)")

    # 3. country must be a str (FR-014)
    if not isinstance(country, str):
        raise TypeError("country must be a str")

    # 4. weight range (FR-009, FR-010)
    if weight_g < 1:
        raise ValueError("weight_g must be at least 1 g")
    if weight_g > card.max_weight_g:
        raise ValueError(
            f"weight_g must not exceed the maximum of {card.max_weight_g} g"
        )

    # 5. country presence and format (FR-013, FR-014)
    normalized = _normalize_country(country, card)
    if not normalized:
        raise ValueError("country must not be empty")
    if not _COUNTRY_PATTERN.fullmatch(normalized):
        raise ValueError(
            f"country {country!r} is not a valid two-letter country code"
        )

    return normalized


def _zone_multiplier(country: str, card: RateCard) -> int:
    """Return the zone multiplier for a normalized country code (FR-004, FR-005)."""
    if country == "GB":
        return 1
    if country in card.eu_countries:
        return card.eu_multiplier
    return card.other_multiplier


def _gb_standard(weight_g: int, card: RateCard) -> int:
    """GB price in pence using integer math only (FR-003)."""
    if weight_g <= card.gb_flat_max_g:
        return card.gb_base_p
    # Ceiling division: number of started bands above the flat rate.
    extra_bands = (weight_g - card.gb_flat_max_g + card.band_g - 1) // card.band_g
    return card.gb_base_p + card.gb_increment_p * extra_bands


def _price(weight_g: int, country: str, express: bool, card: RateCard) -> int:
    """Validate the inputs and compute the price in integer pence."""
    normalized = _validate(weight_g, country, express, card)

    if express:
        # Express is GB-only (FR-006).
        if normalized != "GB":
            raise ValueError(
                f"express is only available for GB, not {normalized!r}"
            )
        std = _gb_standard(weight_g, card)
        # Ceiling of std * numerator / denominator, in integers.
        return (
            std * card.express_numerator + card.express_denominator - 1
        ) // card.express_denominator

    return _gb_standard(weight_g, card) * _zone_multiplier(normalized, card)


def ship_cost(weight_g: int, country: str, express: bool = False) -> int:
    """Return the shipping cost in integer pence.

    Args:
        weight_g: Parcel weight in grams, 1 to 30000 inclusive.
        country: Destination country code. ``"UK"`` is treated as ``"GB"``.
        express: Express delivery. Available for GB only.

    Returns:
        The price in pence, as an ``int``.

    Raises:
        TypeError: If an argument has the wrong type.
        ValueError: If the weight is out of range, the country is invalid,
            or express is requested for a non-GB destination.
    """
    return _price(weight_g, country, express, DEFAULT_RATE_CARD)
