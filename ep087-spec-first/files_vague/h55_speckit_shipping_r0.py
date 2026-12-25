"""Parcel shipping cost calculation.

Public API:
    ship_cost(weight_g: int, country: str, express: bool = False) -> int

Returns the shipping price in integer pence (GBP minor units).

Pricing rules:
    GB base price (standard, GB zone):
        350p for 1 to 1000 g.
        Above 1000 g: 350p + 100p for each started 500 g over 1000 g.
        Example: 1001 g = 450p, 1501 g = 550p.

    Zone multiplier applied to the GB base price:
        GB (United Kingdom)  x1
        EU (FR, DE, ES, IT, NL, IE)  x2
        ROW (every other valid ISO 3166-1 alpha-2 code)  x3

    Express:
        Available for GB only. Adds 50% to the standard price, rounded up
        to the next penny. Express to any other country raises ValueError.

    Weight limit: 1 to 30000 g inclusive, for all zones.

Validation order (first failure wins):
    1. weight_g must be int (not bool)       -> TypeError
    2. express must be bool                  -> TypeError
    3. country must be str                   -> TypeError
    4. 1 <= weight_g <= 30000                -> ValueError
    5. normalized country must be ISO code   -> ValueError
    6. express=True requires zone GB         -> ValueError

Country codes are normalized with strip() and upper() before lookup.

Maintenance: ISO_ALPHA2 must be updated by hand when ISO 3166-1 codes change.
The module uses integer arithmetic only, so no floating-point rounding occurs.
"""

MAX_WEIGHT_G = 30000
GB_BASE_PENCE = 350
GB_FREE_TIER_G = 1000
GB_BLOCK_G = 500
GB_BLOCK_PENCE = 100

ZONE_MULTIPLIER = {"GB": 1, "EU": 2, "ROW": 3}

EU_COUNTRIES = frozenset({"FR", "DE", "ES", "IT", "NL", "IE"})

# All 249 officially assigned ISO 3166-1 alpha-2 codes.
ISO_ALPHA2 = frozenset(
    """
    AD AE AF AG AI AL AM AO AQ AR AS AT AU AW AX AZ
    BA BB BD BE BF BG BH BI BJ BL BM BN BO BQ BR BS BT BV BW BY BZ
    CA CC CD CF CG CH CI CK CL CM CN CO CR CU CV CW CX CY CZ
    DE DJ DK DM DO DZ
    EC EE EG EH ER ES ET
    FI FJ FK FM FO FR
    GA GB GD GE GF GG GH GI GL GM GN GP GQ GR GS GT GU GW GY
    HK HM HN HR HT HU
    ID IE IL IM IN IO IQ IR IS IT
    JE JM JO JP
    KE KG KH KI KM KN KP KR KW KY KZ
    LA LB LC LI LK LR LS LT LU LV LY
    MA MC MD ME MF MG MH MK ML MM MN MO MP MQ MR MS MT MU MV MW MX MY MZ
    NA NC NE NF NG NI NL NO NP NR NU NZ
    OM
    PA PE PF PG PH PK PL PM PN PR PS PT PW PY
    QA
    RE RO RS RU RW
    SA SB SC SD SE SG SH SI SJ SK SL SM SN SO SR SS ST SV SX SY SZ
    TC TD TF TG TH TJ TK TL TM TN TO TR TT TV TW TZ
    UA UG UM US UY UZ
    VA VC VE VG VI VN VU
    WF WS
    YE YT
    ZA ZM ZW
    """.split()
)


def _normalize_country(country: str) -> str:
    """Strip surrounding whitespace and uppercase a country code."""
    return country.strip().upper()


def _zone(code: str) -> str:
    """Map a normalized ISO code to a pricing zone: "GB", "EU", or "ROW"."""
    if code == "GB":
        return "GB"
    if code in EU_COUNTRIES:
        return "EU"
    return "ROW"


def _gb_base(weight_g: int) -> int:
    """Standard GB base price in pence for a validated weight (1 to 30000 g)."""
    if weight_g <= GB_FREE_TIER_G:
        return GB_BASE_PENCE
    # Integer ceiling of (weight_g - GB_FREE_TIER_G) / GB_BLOCK_G.
    blocks = (weight_g - GB_FREE_TIER_G + GB_BLOCK_G - 1) // GB_BLOCK_G
    return GB_BASE_PENCE + GB_BLOCK_PENCE * blocks


def _express_price(standard: int) -> int:
    """Standard price plus 50%, rounded up to the next penny (integer only)."""
    return (3 * standard + 1) // 2


def ship_cost(weight_g: int, country: str, express: bool = False) -> int:
    """Return the shipping cost in integer pence.

    Raises:
        TypeError: weight_g is not an int (bools are rejected), express is not
            a bool, or country is not a str.
        ValueError: weight_g is outside 1..30000, country is not a valid ISO
            3166-1 alpha-2 code, or express=True for a non-GB destination.
    """
    # 1-3. Type checks run first, so wrong types always raise TypeError.
    if not isinstance(weight_g, int) or isinstance(weight_g, bool):
        raise TypeError("weight_g must be an int")
    if not isinstance(express, bool):
        raise TypeError("express must be a bool")
    if not isinstance(country, str):
        raise TypeError("country must be a str")

    # 4. Weight range (inclusive on both ends).
    if not 1 <= weight_g <= MAX_WEIGHT_G:
        raise ValueError(f"weight_g must be between 1 and {MAX_WEIGHT_G}")

    # 5. Country must be a known ISO code after normalization.
    code = _normalize_country(country)
    if code not in ISO_ALPHA2:
        raise ValueError(f"unknown country code: {country!r}")

    zone = _zone(code)

    # 6. Express is available for GB only.
    if express and zone != "GB":
        raise ValueError("express delivery is only available to GB")

    standard = ZONE_MULTIPLIER[zone] * _gb_base(weight_g)
    if express:
        return _express_price(standard)
    return standard
