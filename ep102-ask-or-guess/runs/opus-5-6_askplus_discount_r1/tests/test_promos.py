from datetime import datetime, timezone

import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.receipt import render_receipt

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_percent_code_taxes_discounted_subtotal(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="SAVE10")
    assert o.promo_code == "SAVE10"
    assert o.subtotal == Money(4990)
    assert o.discount == Money(499)
    assert o.tax == Money(281)  # 44.91 * 6.25%
    assert o.total == Money(4772)
    event = events.named("order.placed")[0]
    assert (event["promo_code"], event["discount"], event["total"]) == ("SAVE10", "4.99", "47.72")


def test_fixed_code(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON, code="TENOFF")
    assert (o.discount, o.total) == (Money(1000), Money(1495))


def test_fixed_code_stops_at_zero(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert (o.discount, o.tax, o.total) == (Money(399), Money(0), Money(0))


def test_case_and_spaces_ignored(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON, code=" save10 ")
    assert o.promo_code == "SAVE10"


@pytest.mark.parametrize("code", [None, "", "  "])
def test_no_code(store, code):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code=code)
    assert o.promo_code is None
    assert o.discount == Money(0)
    assert o.total == o.subtotal + o.tax
    assert "promo_code" not in events.named("order.placed")[0]
    assert "Discount" not in render_receipt(o)


@pytest.mark.parametrize("code", ["NOPE", "FIVEOFF", 10])  # unknown, expired, not text
def test_bad_code_changes_nothing(store, code):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code=code)
    assert store.get_product("MUG-TI").stock == 40
    assert not store.orders
    assert not events.EVENTS


def test_expires_at_end_of_shop_day(store):
    # Midnight in New York after 2027-03-31 is 04:00 UTC on April 1.
    last = datetime(2027, 4, 1, 3, 59, tzinfo=timezone.utc)
    place_order(store, "c1", {"MUG-TI": 1}, "NY", now=last, code="SAVE10")
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=last.replace(hour=4, minute=0), code="SAVE10")


def test_welcome_is_first_order_only(store):
    first = place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code="WELCOME15")
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code="WELCOME15")
    place_order(store, "c2", {"MUG-TI": 1}, "NY", now=NOON, code="WELCOME15")
    first.status = "cancelled"
    place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code="WELCOME15")


def test_other_codes_are_reusable(store):
    for _ in range(2):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code="SAVE10")


def test_receipt_shows_discount_and_matches_order(store):
    cart = {"MUG-TI": 1, "SOCK-W": 3, "LAMP-H": 1}
    o = place_order(store, "c1", cart, "NY", now=NOON, code="SAVE10")
    assert render_receipt(o).splitlines()[-4:] == [
        f"Subtotal  {o.subtotal}",
        f"Discount (SAVE10)  -{o.discount}",
        f"Tax (NY 8.87500%)  {o.tax}",
        f"Total  {o.total}",
    ]
