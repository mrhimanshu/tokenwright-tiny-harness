import math

MAX_WEIGHT_G = 30000
EU_COUNTRIES = frozenset({"FR", "DE", "ES", "IT", "NL", "IE"})


def ship_cost(weight_g: int, country: str, express: bool = False) -> int:
    """Return the shipping cost in integer pence.

    Standard pricing:
      - GB: 350p for 1-1000 g, plus 100p for each started 500 g above 1000 g.
      - EU (FR, DE, ES, IT, NL, IE): double the GB price.
      - Any other country: triple the GB price.

    Express adds 50% to the standard price (rounded up to the next penny).
    Express is only available for GB.

    Raises ValueError for weights <= 0 or > 30000 g, and for express
    shipments to any country other than GB.
    """
    if weight_g <= 0:
        raise ValueError("weight_g must be greater than 0")
    if weight_g > MAX_WEIGHT_G:
        raise ValueError(f"weight_g must not exceed {MAX_WEIGHT_G}")

    code = country.strip().upper()

    if express and code != "GB":
        raise ValueError("express shipping is only available to GB")

    if weight_g <= 1000:
        gb_price = 350
    else:
        extra_blocks = math.ceil((weight_g - 1000) / 500)
        gb_price = 350 + 100 * extra_blocks

    if code == "GB":
        standard = gb_price
    elif code in EU_COUNTRIES:
        standard = gb_price * 2
    else:
        standard = gb_price * 3

    if express:
        # 50% surcharge, rounded up to the next penny, in integer arithmetic.
        return (3 * standard + 1) // 2

    return standard
