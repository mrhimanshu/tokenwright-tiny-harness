from datetime import datetime, timezone
import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.receipt import render_receipt

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_percent_comes_off_before_tax(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "NY", now=NOON, code="SAVE10")
    assert o.subtotal == Money(6339)
    assert o.discount == Money(634)
    assert o.tax == Money(506)  # 8.875% of 57.05
    assert o.total == Money(6211)
    e = events.named("order.placed")[0]
    assert (e["total"], e["discount"], e["discount_code"]) == ("62.11", "6.34", "SAVE10")


def test_fixed_discount_and_receipt_match_charge(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="TENOFF")
    assert (o.discount, o.tax, o.total) == (Money(1000), Money(249), Money(4239))
    assert render_receipt(o).splitlines()[-4:] == [
        "Subtotal  $49.90", "Discount (TENOFF)  -$10.00", "Tax (TX 6.2500%)  $2.49", "Total  $42.39",
    ]


def test_fixed_discount_is_capped_at_subtotal(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert (o.discount, o.tax, o.total) == (Money(399), Money(0), Money(0))


@pytest.mark.parametrize("code", ["BOGUS", "FIVEOFF", 10])
def test_bad_code_places_no_order(store, code):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "TX", now=NOON, code=code)
    assert store.get_product("MUG-TI").stock == 40
    assert not store.orders
    assert not events.EVENTS


def test_expiry_is_end_of_day_on_shop_clock(store):
    # FIVEOFF expires 2026-12-31; midnight in New York is 05:00 UTC.
    last = datetime(2027, 1, 1, 4, 59, tzinfo=timezone.utc)
    assert place_order(store, "c1", {"MUG-TI": 1}, "OR", now=last, code="FIVEOFF").discount == Money(500)
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "OR", now=last.replace(hour=5, minute=0), code="FIVEOFF")


def test_code_ignores_case_and_surrounding_space(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON, code=" save10 ")
    assert o.discount_code == "SAVE10"


@pytest.mark.parametrize("code", [None, "", "  "])
def test_no_code_means_no_discount(store, code):
    o = place_order(store, "c1", {"MUG-TI": 1}, "TX", now=NOON, code=code)
    assert (o.discount, o.discount_code) == (Money(0), None)
    assert o.total == o.subtotal + o.tax
    assert "Discount" not in render_receipt(o)
