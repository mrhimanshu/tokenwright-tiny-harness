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


@pytest.mark.parametrize("placed_utc, local_day", [
    (datetime(2027, 1, 15, 4, 59, tzinfo=timezone.utc), date(2027, 1, 14)),  # 23:59 EST
    (datetime(2027, 1, 15, 5, 0, tzinfo=timezone.utc), date(2027, 1, 15)),   # 00:00 EST
    (datetime(2027, 7, 15, 3, 59, tzinfo=timezone.utc), date(2027, 7, 14)),  # 23:59 EDT
    (datetime(2027, 7, 15, 4, 0, tzinfo=timezone.utc), date(2027, 7, 15)),   # 00:00 EDT
])
def test_daily_sales_uses_shop_day(store, placed_utc, local_day):
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=placed_utc)
    assert daily_sales(store, local_day) == (1, o.total)
    other_day = date(local_day.year, local_day.month, 29 - local_day.day)  # 14 <-> 15
    assert daily_sales(store, other_day)[0] == 0


def test_monthly_sales_uses_shop_month(store):
    late_new_years_eve = datetime(2027, 1, 1, 3, 0, tzinfo=timezone.utc)  # 22:00 EST, Dec 31
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=late_new_years_eve)
    assert monthly_sales(store, 2026, 12) == (1, o.total)
    assert monthly_sales(store, 2027, 1)[0] == 0


def test_reports(store):
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON)
    assert daily_sales(store, date(2027, 1, 14)) == (1, o.total)
    assert monthly_sales(store, 2027, 1) == (1, o.total)
