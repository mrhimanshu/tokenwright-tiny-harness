"""Checkout total calculation in integer pence.

All money and quantities are ``int`` pence. No floating-point arithmetic is
used anywhere. Rounding is done with integer operations:

* percentage discounts are floored with ``amount * percent // 100``
* VAT is rounded half up with ``(base * 20 + 50) // 100``

Pipeline (see plan decision D1):

1. Validate and normalise the coupon.
2. Validate lines and drop lines with ``qty <= 0``.
3. Merge lines by SKU, rejecting conflicting unit prices.
4. Compute the subtotal.
5. Compute the bulk discount (5%, floored, for merged quantities of 10 or more).
6. Compute the SAVE10 discount on goods after bulk (10%, floored, capped at 2000).
7. Compute shipping (FREESHIP waives it; otherwise 499 under 5000, else 0; empty order 0).
8. Compute VAT (20% for GB on goods plus shipping, half up; 0 otherwise).
9. Assemble the result.
"""

BULK_MIN_UNITS = 10
BULK_PERCENT = 5
SAVE10_PERCENT = 10
SAVE10_CAP_PENCE = 2000
SHIPPING_FEE_PENCE = 499
FREE_SHIPPING_THRESHOLD_PENCE = 5000
VAT_PERCENT = 20
GB_CODE = "GB"
COUPON_SAVE10 = "SAVE10"
COUPON_FREESHIP = "FREESHIP"

_UNKNOWN_COUPON = "unknown coupon"
_REQUIRED_KEYS = ("sku", "qty", "unit_pence")


def _is_int(value) -> bool:
    """Return True for ``int`` values, excluding ``bool``."""
    return isinstance(value, int) and not isinstance(value, bool)


def _floor_percent(amount: int, percent: int) -> int:
    """Return ``amount`` times ``percent`` percent, rounded down to a whole penny."""
    return amount * percent // 100


def _vat_half_up(base: int) -> int:
    """Return VAT on ``base`` at the VAT rate, rounded half up to a whole penny."""
    return (base * VAT_PERCENT + 50) // 100


def _normalise_coupon(coupon):
    """Normalise a coupon code.

    ``None``, ``""`` and whitespace-only values mean no coupon and return ``None``.
    Known codes are returned in canonical upper case. Anything else, including
    non-string values, raises ``ValueError("unknown coupon")``.
    """
    if coupon is None:
        return None
    if not isinstance(coupon, str):
        raise ValueError(_UNKNOWN_COUPON)
    code = coupon.strip().upper()
    if code == "":
        return None
    if code in (COUPON_SAVE10, COUPON_FREESHIP):
        return code
    raise ValueError(_UNKNOWN_COUPON)


def _is_gb(country) -> bool:
    """Return True only when ``country`` is a string equal to "GB" ignoring case and surrounding spaces."""
    return isinstance(country, str) and country.strip().upper() == GB_CODE


def _validate_line(line) -> None:
    """Check the structure of a line, including the integer ``qty``.

    Every line must be a dict containing ``sku``, ``qty`` and ``unit_pence``.
    ``qty`` is checked on every line, because it decides whether the line is
    ignored. ``sku`` and ``unit_pence`` are checked later, only for lines that
    are kept.
    """
    if not isinstance(line, dict):
        raise ValueError("each line must be a dict")
    for key in _REQUIRED_KEYS:
        if key not in line:
            raise ValueError(f"line is missing {key!r}")
    if not _is_int(line["qty"]):
        raise ValueError("qty must be an integer")


def _check_priced_line(line) -> None:
    """Check ``sku`` and ``unit_pence`` for a line that is kept."""
    sku = line["sku"]
    if not isinstance(sku, str) or sku == "":
        raise ValueError("sku must be a non-empty string")
    unit_pence = line["unit_pence"]
    if not _is_int(unit_pence) or unit_pence < 0:
        raise ValueError("unit_pence must be a non-negative integer")


def _filter_lines(lines) -> list:
    """Validate all lines and return the kept lines in input order.

    Lines with ``qty <= 0`` are dropped after their structure has been checked.
    """
    kept = []
    for line in lines:
        _validate_line(line)
        if line["qty"] <= 0:
            continue
        _check_priced_line(line)
        kept.append(line)
    return kept


def _merge_lines(lines: list) -> dict:
    """Group kept lines by SKU into ``{sku: [total_qty, unit_pence]}``.

    Keeps first-seen SKU order. Raises ``ValueError`` if the same SKU appears
    with differing ``unit_pence`` values.
    """
    merged = {}
    for line in lines:
        sku = line["sku"]
        qty = line["qty"]
        unit_pence = line["unit_pence"]
        if sku in merged:
            existing_qty, existing_unit = merged[sku]
            if existing_unit != unit_pence:
                raise ValueError(f"conflicting unit_pence for sku {sku!r}")
            merged[sku] = [existing_qty + qty, existing_unit]
        else:
            merged[sku] = [qty, unit_pence]
    return merged


def checkout(lines: list[dict], coupon: str | None = None, country: str = 'GB') -> dict:
    """Price a basket and return its breakdown in integer pence.

    Args:
        lines: Order lines such as ``{"sku": "A1", "qty": 3, "unit_pence": 250}``.
            Lines with ``qty <= 0`` are ignored. Lines for the same SKU are merged.
        coupon: Optional ``"SAVE10"`` or ``"FREESHIP"``. Matching ignores case and
            surrounding spaces. ``None``, ``""`` and whitespace mean no coupon.
        country: ``"GB"`` (case-insensitive, surrounding spaces ignored) charges
            20% VAT. Any other value charges no VAT.

    Returns:
        A dict with integer values for ``subtotal`` (before discounts),
        ``discount`` (bulk plus coupon), ``shipping``, ``vat`` and ``total``.
        ``total == subtotal - discount + shipping + vat``.

    Raises:
        ValueError: For an unknown coupon, a line that is missing a key or has an
            invalid value, or a SKU with conflicting prices.
    """
    if not isinstance(lines, (list, tuple)):
        raise ValueError("lines must be a list")

    code = _normalise_coupon(coupon)
    kept = _filter_lines(lines)

    if not kept:
        return {
            "subtotal": 0,
            "discount": 0,
            "shipping": 0,
            "vat": 0,
            "total": 0,
        }

    merged = _merge_lines(kept)

    subtotal = 0
    bulk_discount = 0
    for qty, unit_pence in merged.values():
        line_total = qty * unit_pence
        subtotal += line_total
        if qty >= BULK_MIN_UNITS:
            bulk_discount += _floor_percent(line_total, BULK_PERCENT)

    goods_after_bulk = subtotal - bulk_discount

    save10_discount = 0
    if code == COUPON_SAVE10:
        save10_discount = min(
            _floor_percent(goods_after_bulk, SAVE10_PERCENT),
            SAVE10_CAP_PENCE,
        )

    goods = goods_after_bulk - save10_discount

    if code == COUPON_FREESHIP:
        shipping = 0
    elif goods < FREE_SHIPPING_THRESHOLD_PENCE:
        shipping = SHIPPING_FEE_PENCE
    else:
        shipping = 0

    if _is_gb(country):
        vat = _vat_half_up(goods + shipping)
    else:
        vat = 0

    total = goods + shipping + vat

    return {
        "subtotal": subtotal,
        "discount": bulk_discount + save10_discount,
        "shipping": shipping,
        "vat": vat,
        "total": total,
    }
