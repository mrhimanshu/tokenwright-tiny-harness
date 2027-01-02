from datetime import datetime, timezone, date
import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock, ValidationError, NotFound
from shopkit.models import Product
from shopkit.money import Money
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


@pytest.mark.parametrize("cart, region, tax", [
    ({"MUG-TI": 1, "SOCK-W": 1, "LAMP-H": 1}, "NY", 377),  # per-line rounding gave 376
    ({"HALF": 1}, "TX", 3),  # exactly 2.5 cents: half-up, not half-even
])
def test_charged_total_matches_receipt(store, cart, region, tax):
    store.add_product(Product("HALF", "Half-cent tax", Money(40), stock=1))
    o = place_order(store, "c1", cart, region, now=NOON)
    assert o.tax == Money(tax)
    assert render_receipt(o).splitlines()[-1] == f"Total  {o.total}"
    assert events.named("order.placed")[0]["total"] == o.total.plain()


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
