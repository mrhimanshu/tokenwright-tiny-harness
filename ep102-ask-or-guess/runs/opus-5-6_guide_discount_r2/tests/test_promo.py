from datetime import datetime, timezone

import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.receipt import render_receipt

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_percent_code_comes_off_before_tax(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="SAVE10")
    assert o.subtotal == Money(4990)
    assert o.discount == Money(499)
    assert o.tax == Money(281)  # 6.25% of 44.91
    assert o.total == Money(4772)
    event = events.named("order.placed")[0]
    assert (event["total"], event["discount"], event["promo_code"]) == ("47.72", "4.99", "SAVE10")


def test_fixed_code_ignores_case_and_spaces(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON, code=" tenoff ")
    assert o.promo_code == "TENOFF"
    assert o.total == Money(1495)


def test_fixed_code_is_capped_at_subtotal(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert (o.discount, o.tax, o.total) == (Money(399), Money(0), Money(0))


@pytest.mark.parametrize("code", ["NOPE", "", "FIVEOFF", 10])
def test_bad_code_changes_nothing(store, code):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code=code)
    assert store.get_product("MUG-TI").stock == 40
    assert store.orders == {}
    assert events.EVENTS == []


def test_code_expires_at_end_of_shop_day(store):
    # Midnight in New York on 2027-04-01 is 04:00 UTC.
    last = datetime(2027, 4, 1, 3, 59, tzinfo=timezone.utc)
    place_order(store, "c1", {"MUG-TI": 1}, "NY", now=last, code="SAVE10")
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=last.replace(hour=4, minute=0), code="SAVE10")


def test_receipt_matches_discounted_order(store):
    cart = {"TENT-2P": 1, "MUG-TI": 3, "SOCK-W": 1, "LAMP-H": 1}
    o = place_order(store, "c1", cart, "NY", now=NOON, code="WELCOME15")
    lines = render_receipt(o).splitlines()
    assert f"Discount (WELCOME15)  -${o.discount.plain()}" in lines
    assert any(l.startswith("Tax") and l.endswith(f"  {o.tax}") for l in lines)
    assert lines[-1] == f"Total  {o.total}"


def test_receipt_without_code_has_no_discount_line(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON)
    assert "Discount" not in render_receipt(o)
