from datetime import datetime, timezone

import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.receipt import render_receipt

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_percent_code_comes_off_before_tax(store):
    o = place_order(store, "c1", {"TENT-2P": 1}, "NY", now=NOON, code=" save10 ")
    assert o.promo_code == "SAVE10"
    assert o.discount == Money.from_str("19.00")
    assert o.tax == Money.from_str("15.18")  # 8.875% of 170.99
    assert o.total == Money.from_str("186.17")
    receipt = render_receipt(o)
    assert "Discount (SAVE10)  -$19.00" in receipt
    assert "Total  $186.17" in receipt


def test_fixed_code_stops_at_zero(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert o.discount == Money.from_str("3.99")
    assert o.tax == o.total == Money.zero()


@pytest.mark.parametrize("code", ["NOPE", "", "FIVEOFF", 10])
def test_bad_code_rejects_order_without_side_effects(store, code):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code=code)
    assert store.get_product("MUG-TI").stock == 40
    assert not store.orders
    assert not events.EVENTS


def test_expiry_day_is_valid_until_midnight_shop_time(store):
    # 2027-04-01 03:59 UTC is still 31 March in New York; one minute later it isn't.
    place_order(store, "c1", {"MUG-TI": 1}, "NY", now=datetime(2027, 4, 1, 3, 59, tzinfo=timezone.utc), code="SAVE10")
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=datetime(2027, 4, 1, 4, 0, tzinfo=timezone.utc), code="SAVE10")


def test_welcome15_is_first_order_only(store):
    first = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON, code="WELCOME15")
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON, code="welcome15")
    place_order(store, "c2", {"MUG-TI": 1}, "OR", now=NOON, code="WELCOME15")

    first.status = "cancelled"
    place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON, code="WELCOME15")


def test_other_codes_can_be_reused(store):
    for _ in range(2):
        place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON, code="SAVE10")
    assert len(store.orders) == 2


def test_tax_is_rounded_once_not_per_line(store):
    # Per line: 221 + 120 + 35 = 376 cents. Once on 42.43: 376.57 -> 377.
    o = place_order(store, "c1", {"MUG-TI": 1, "SOCK-W": 1, "LAMP-H": 1}, "NY", now=NOON)
    assert o.tax == o.subtotal.times_rate("0.08875")
    assert f"Tax (NY 8.87500%)  {o.tax}" in render_receipt(o)
