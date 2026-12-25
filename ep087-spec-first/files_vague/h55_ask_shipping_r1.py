EU_COUNTRIES = frozenset({"FR", "DE", "ES", "IT", "NL", "IE"})
MAX_WEIGHT_G = 30_000


def _uk_base_price(weight_g: int) -> int:
    """UK price in pence: 350p up to 1000g, then 100p per started 500g above 1000g."""
    if weight_g <= 1000:
        return 350
    extra = weight_g - 1000
    started_blocks = -(-extra // 500)  # ceiling division
    return 350 + 100 * started_blocks


def ship_cost(weight_g: int, country: str, express: bool = False) -> int:
    """Return the shipping cost in integer pence.

    Raises:
        TypeError: if weight_g is not an int or country is not a str.
        ValueError: if weight is not in 1..30000g, the country code is malformed,
                    or express is requested for a non-GB destination.
    """
    if isinstance(weight_g, bool) or not isinstance(weight_g, int):
        raise TypeError("weight_g must be an int")
    if weight_g <= 0:
        raise ValueError("weight_g must be positive")
    if weight_g > MAX_WEIGHT_G:
        raise ValueError(f"weight_g must not exceed {MAX_WEIGHT_G}")

    if not isinstance(country, str):
        raise TypeError("country must be a str")
    code = country.strip().upper()
    if len(code) != 2 or not code.isascii() or not code.isalpha():
        raise ValueError(f"country must be a two-letter code, got {country!r}")

    base = _uk_base_price(weight_g)

    if express:
        if code != "GB":
            raise ValueError("express is only available for GB")
        # Add 50% and round up to the next penny: ceil(base * 3 / 2)
        return -(-(base * 3) // 2)

    if code == "GB":
        return base
    if code in EU_COUNTRIES:
        return base * 2
    return base * 3
