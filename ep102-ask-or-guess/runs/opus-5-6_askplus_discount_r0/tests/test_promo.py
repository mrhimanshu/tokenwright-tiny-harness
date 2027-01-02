from datetime import datetime, timezone
import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.money import Money
from shopkit.receipt import render_receipt

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_percent_code_taxes_discounted_subtotal(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON, code=" save10 ")
    assert o.promo_code == "SAVE10"
    assert (o.subtotal, o.discount) == (Money(4990), Money(499))
    assert (o.tax, o.total) == (Money(281), Money(4772))  # 44.91 * 6.25% = 2.807
    placed = events.named("order.placed")[0]
    assert (placed["promo_code"], placed["discount"], placed["total"]) == ("SAVE10", "4.99", "47.72")


def test_fixed_code(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR", now=NOON, code="TENOFF")
    assert o.total == Money(1495)


def test_fixed_code_is_capped_at_subtotal(store):
    o = place_order(store, "c1", {"LAMP-H": 1}, "NY", now=NOON, code="TENOFF")
    assert o.discount == Money(399)
    assert o.tax == o.total == Money.zero()


@pytest.mark.parametrize("code", ["NOPE", "", "FIVEOFF", 10])  # FIVEOFF expired 2026-12-31
def test_bad_code_rejects_order_and_leaves_stock(store, code):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code=code)
    assert store.get_product("MUG-TI").stock == 40
    assert not store.orders
    assert not events.EVENTS


def test_code_valid_until_midnight_shop_time(store):
    last_minute = datetime(2027, 1, 1, 4, 59, tzinfo=timezone.utc)  # 23:59 Dec 31 in New York
    place_order(store, "c1", {"MUG-TI": 1}, "NY", now=last_minute, code="FIVEOFF")
    midnight = datetime(2027, 1, 1, 5, 0, tzinfo=timezone.utc)
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=midnight, code="FIVEOFF")


def test_welcome15_first_order_only(store):
    first = place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code="WELCOME15")
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code="WELCOME15")
    place_order(store, "c2", {"MUG-TI": 1}, "NY", now=NOON, code="WELCOME15")
    first.status = "cancelled"
    place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code="WELCOME15")


def test_other_codes_are_reusable(store):
    for _ in range(2):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code="SAVE10")
    assert len(store.orders) == 2


def test_receipt_matches_charge(store):
    o = place_order(store, "c1", {"MUG-TI": 1, "SOCK-W": 3, "LAMP-H": 1}, "NY", now=NOON, code="SAVE10")
    lines = render_receipt(o).splitlines()
    assert lines[-4:] == [
        f"Subtotal  {o.subtotal}",
        f"Discount (SAVE10)  -{o.discount}",
        f"Tax (NY 8.87500%)  {o.tax}",
        f"Total  {o.total}",
    ]


def test_no_code_unchanged(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON)
    assert o.promo_code is None and o.discount == Money.zero()
    assert "Discount" not in render_receipt(o)
    assert set(events.EVENTS[0]) == {"name", "order_id", "customer_id", "total"}
