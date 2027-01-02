from datetime import datetime, timezone
import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.receipt import render_receipt

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_percent_code(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code="SAVE10")
    assert o.code == "SAVE10"
    assert o.subtotal == Money.from_str("49.90")
    assert o.discount == Money.from_str("4.99")
    assert o.tax == Money.from_str("2.81")  # 6.25% of 44.91
    assert o.total == Money.from_str("47.72")
    assert events.named("order.placed")[0]["total"] == "47.72"


def test_fixed_code_and_receipt(store):
    o = place_order(store, "c1", {"MUG-TI": 1, "SOCK-W": 3}, "NY", now=NOON, code="TENOFF")
    assert o.discount == Money.from_str("10.00")
    receipt = render_receipt(o)
    assert "Discount (TENOFF)  $-10.00" in receipt
    assert f"  {o.tax}\nTotal  {o.total}" in receipt


def test_fixed_code_never_goes_below_zero(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert o.discount == o.subtotal
    assert o.total == Money.zero()


def test_expiry_uses_shop_day(store):
    # FIVEOFF expires 2026-12-31; New York is UTC-5.
    last_minute = datetime(2027, 1, 1, 4, 59, tzinfo=timezone.utc)
    midnight = datetime(2027, 1, 1, 5, 0, tzinfo=timezone.utc)
    place_order(store, "c1", {"MUG-TI": 1}, "OR", now=last_minute, code="FIVEOFF")
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "OR", now=midnight, code="FIVEOFF")


@pytest.mark.parametrize("code", ["NOPE", "", "FIVEOFF"])
def test_rejected_code_changes_nothing(store, code):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code=code)
    assert store.orders == {}
    assert store.get_product("MUG-TI").stock == 40
    assert events.EVENTS == []


def test_receipt_without_code_has_no_discount_line(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON)
    assert o.discount == Money.zero()
    assert "Discount" not in render_receipt(o)
