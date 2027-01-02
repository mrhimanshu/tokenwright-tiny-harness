from datetime import datetime, timezone, date
import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock, ValidationError, NotFound
from shopkit.models import LineItem, Order
from shopkit.money import Money
from shopkit.pricing import compute_totals
from shopkit.receipt import render_receipt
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


@pytest.mark.parametrize("prices, region, tax", [
    ([10, 10], "CA", 1),  # per line: 0.725 + 0.725 rounds to 2 cents
    ([5, 5], "NY", 1),    # per line: 0.44 + 0.44 rounds to 0 cents
    ([200], "CA", 15),    # exactly 14.5 cents rounds up
])
def test_tax_is_rounded_once_half_up_and_matches_receipt(prices, region, tax):
    items = [LineItem(f"S{n}", 1, Money(p)) for n, p in enumerate(prices)]
    subtotal, charged_tax, tot = compute_totals(items, region)
    assert charged_tax == Money(tax)
    order = Order("o1", "c1", items, region, NOON, subtotal, charged_tax, tot)
    assert render_receipt(order).endswith(f"Total  {tot}")


def test_out_of_stock(store):
    with pytest.raises(OutOfStock):
        place_order(store, "c1", {"LAMP-H": 9}, "NY", now=NOON)


def test_unknown_region_and_sku(store):
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"MUG-TI": 1}, "ZZ", now=NOON)
    with pytest.raises(NotFound):
        place_order(store, "c1", {"NOPE": 1}, "NY", now=NOON)


def test_reports(store):
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON)
    assert daily_sales(store, date(2027, 1, 14)) == (1, o.total)
    assert monthly_sales(store, 2027, 1) == (1, o.total)
