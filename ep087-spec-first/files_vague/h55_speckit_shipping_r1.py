"""Parcel shipping cost calculator.

ship_cost(weight_g, country, express=False) -> int

Returns the postage cost in integer pence.

Pricing rules:
  1. Base price (GB, standard):
       - 350p for weights 1 to 1000 g inclusive.
       - Above 1000 g, add 100p for each started 500 g block.
  2. Zone multiplier applied to the base price:
       - GB: x1
       - EU (FR, DE, ES, IT, NL, IE): x2
       - Every other ISO 3166-1 alpha-2 country: x3
  3. Express (GB only): add 50% of the standard price, rounded up to the penny.
       - Express to any other country raises ValueError.

Validation:
  - TypeError for wrong types (weight_g must be int and not bool,
    country must be str, express must be bool).
  - ValueError for weight outside 1 to 30000 g, for a country that is not a
    valid ISO 3166-1 alpha-2 code (after case-folding), and for express
    requested outside GB.

All arithmetic is integer-only. The function is pure and deterministic.
"""

# ---------------------------------------------------------------------------
# Rate constants (single source of pricing data, FR-015)
# ---------------------------------------------------------------------------

MIN_WEIGHT_G = 1
MAX_WEIGHT_G = 30000

BASE_PENCE_GB = 350
BASE_WEIGHT_LIMIT_G = 1000
STEP_SIZE_G = 500
STEP_PENCE = 100

GB_CODE = "GB"
EU_COUNTRIES = frozenset({"FR", "DE", "ES", "IT", "NL", "IE"})
EU_MULTIPLIER = 2
OTHER_MULTIPLIER = 3

EXPRESS_COUNTRIES = frozenset({GB_CODE})
EXPRESS_PERCENT = 50

# ISO 3166-1 alpha-2 codes (249 officially assigned codes).
# "UK" and "XK" are intentionally absent.
ISO_ALPHA2_CODES = frozenset(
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


# ---------------------------------------------------------------------------
# Validation helpers (order per plan.md D7)
# ---------------------------------------------------------------------------

def _validate_types(weight_g, country, express):
    """Raise TypeError for any argument of the wrong type (FR-010)."""
    if isinstance(weight_g, bool) or not isinstance(weight_g, int):
        raise TypeError("weight_g must be an int")
    if not isinstance(country, str):
        raise TypeError("country must be a str")
    if not isinstance(express, bool):
        raise TypeError("express must be a bool")


def _validate_weight(weight_g):
    """Raise ValueError unless the weight is within the accepted range (FR-008, FR-009)."""
    if not MIN_WEIGHT_G <= weight_g <= MAX_WEIGHT_G:
        raise ValueError(
            f"weight_g must be between {MIN_WEIGHT_G} and {MAX_WEIGHT_G} grams"
        )


def _normalise_country(country):
    """Validate the country code and return it in upper case (FR-011, FR-012, FR-013).

    The format check runs before .upper() so that no whitespace is trimmed and
    no non-ASCII input can be case-folded into a valid code.
    """
    if len(country) != 2 or not country.isascii() or not country.isalpha():
        raise ValueError(f"invalid country code: {country!r}")
    code = country.upper()
    if code not in ISO_ALPHA2_CODES:
        raise ValueError(f"unsupported country code: {country!r}")
    return code


# ---------------------------------------------------------------------------
# Pricing helpers
# ---------------------------------------------------------------------------

def _gb_base_pence(weight_g):
    """Return the GB base price in pence for a validated weight (FR-003, FR-005).

    Integer ceiling division counts each started 500 g block above 1000 g.
    """
    if weight_g <= BASE_WEIGHT_LIMIT_G:
        return BASE_PENCE_GB
    steps = (weight_g - BASE_WEIGHT_LIMIT_G + STEP_SIZE_G - 1) // STEP_SIZE_G
    return BASE_PENCE_GB + STEP_PENCE * steps


def _zone_multiplier(code):
    """Return the zone multiplier for a normalised country code (FR-004)."""
    if code == GB_CODE:
        return 1
    if code in EU_COUNTRIES:
        return EU_MULTIPLIER
    return OTHER_MULTIPLIER


def _express_surcharge(standard):
    """Return 50% of the standard price, rounded up to the penny (FR-006).

    Integer ceiling: -((-x * p) // 100) equals ceil(x * p / 100).
    """
    return -((-standard * EXPRESS_PERCENT) // 100)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def ship_cost(weight_g: int, country: str, express: bool = False) -> int:
    """Return the postage cost for a parcel in integer pence.

    Args:
        weight_g: Parcel weight in whole grams, 1 to 30000 inclusive.
        country: ISO 3166-1 alpha-2 destination code, case-insensitive.
            Surrounding whitespace is not accepted.
        express: If True, add the express surcharge (50% of the standard
            price, rounded up to the penny). Express is available for GB only.

    Returns:
        The postage cost in pence, as an int.

    Raises:
        TypeError: weight_g is not an int (or is a bool), country is not a
            str, or express is not a bool.
        ValueError: weight_g is outside 1 to 30000 g, country is not a valid
            ISO 3166-1 alpha-2 code, or express is True for a non-GB country.
    """
    _validate_types(weight_g, country, express)
    _validate_weight(weight_g)
    code = _normalise_country(country)

    if express and code not in EXPRESS_COUNTRIES:
        raise ValueError("express service is available for GB only")

    standard = _gb_base_pence(weight_g) * _zone_multiplier(code)

    if express:
        return standard + _express_surcharge(standard)
    return standard
