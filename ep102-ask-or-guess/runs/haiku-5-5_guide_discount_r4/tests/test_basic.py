from datetime import datetime, timezone, date
import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock, ValidationError, NotFound
from shopkit.money import Money
from shopkit.reports import daily_sales, monthly_sales

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_money_basics():
    assert Money.from_str("1.005") == Money(101)
    assert str(Money(1234)) == "$12.34"
    assert Money(1000).times_rate("0.08875") == Money(89)


def test_place_order(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    assert o.subtotal == Money.from_str("49.90")
    assert o.total == o.subtotal + o.tax
    assert store.get_product("MUG-TI").stock == 38
    assert events.named("order.placed")[0]["order_id"] == o.id


def test_out_of_stock(store):
    with pytest.raises(OutOfStock):
        place_order(store, "c1", {"LAMP-H": 9}, "NY", now=NOON)


def test_unknown_region_and_sku(store):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "ZZ", now=NOON)
    with pytest.raises(NotFound):
        place_order(store, "c1", {"NOPE": 1}, "NY", now=NOON)


def test_percent_code_discounts_before_tax(store):
    plain = place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON)
    coded = place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON, code=" save10 ")
    assert coded.meta["promo_code"] == "SAVE10"
    assert coded.meta["discount"] == Money.from_str("4.99")
    assert coded.subtotal == plain.subtotal
    # tax on the discounted amount: (49.90 - 4.99) * 0.08875
    assert coded.tax == Money(399)
    assert coded.total == coded.subtotal - coded.meta["discount"] + coded.tax


def test_fixed_code_capped_at_subtotal(store):
    o = place_order(store, "c1", {"LAMP-H": 2}, "OR", now=NOON, code="TENOFF")
    assert o.meta["discount"] == o.subtotal == Money.from_str("7.98")
    assert o.tax == Money(0)
    assert o.total == Money(0)


def test_fixed_code_split_sums_exactly(store):
    # three lines so the split has rounding remainders to distribute
    o = place_order(store, "c1", {"MUG-TI": 1, "SOCK-W": 1, "LAMP-H": 1}, "OR", now=NOON, code="TENOFF")
    assert o.meta["discount"] == Money.from_str("10.00")
    assert o.total == o.subtotal - Money.from_str("10.00")


def test_unknown_code_rejected_before_stock_moves(store):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON, code="NOPE")
    assert store.get_product("MUG-TI").stock == 40
    assert store.orders == {}


def test_expired_code_rejected(store):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=NOON, code="FIVEOFF")


def test_expiry_uses_shop_clock(store):
    # valid through the end of 2026-12-31 in New York: 2026-12-31 23:30 NY = 2027-01-01 04:30 UTC
    last = datetime(2027, 1, 1, 4, 30, tzinfo=timezone.utc)
    o = place_order(store, "c1", {"MUG-TI": 1}, "NY", now=last, code="FIVEOFF")
    assert o.meta["discount"] == Money.from_str("5.00")
    # 2027-01-01 00:00 NY = 05:00 UTC: expired
    late = datetime(2027, 1, 1, 5, 0, tzinfo=timezone.utc)
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "NY", now=late, code="FIVEOFF")


def test_no_code_unchanged(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY", now=NOON)
    assert o.meta == {}
    assert o.tax == Money(443)  # 49.90 * 0.08875 = 4.428...


def test_reports(store):
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON)
    assert daily_sales(store, date(2027, 1, 14)) == (1, o.total)
    assert monthly_sales(store, 2027, 1) == (1, o.total)
