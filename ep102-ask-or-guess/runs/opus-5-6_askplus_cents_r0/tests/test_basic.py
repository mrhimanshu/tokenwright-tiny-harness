from datetime import datetime, timezone, date
import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock, ValidationError, NotFound
from shopkit.models import LineItem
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


@pytest.mark.parametrize("cart, region, tax", [
    # each of these is a cent lower if tax is rounded per line
    ({"MUG-TI": 1, "LAMP-H": 1}, "NY", 257),
    ({"TENT-2P": 1, "MUG-TI": 1}, "NY", 1908),
    ({"TENT-2P": 1, "SOCK-W": 1}, "TX", 1272),
])
def test_charged_total_matches_receipt(store, cart, region, tax):
    o = place_order(store, "c1", cart, region, now=NOON)
    assert o.tax == Money(tax)
    assert render_receipt(o).splitlines()[-1] == f"Total  {o.total}"
    assert events.named("order.placed")[0]["total"] == o.total.plain()


def test_tax_rounds_half_up():
    # 200 cents * 6.25% = 12.5 cents
    assert compute_totals([LineItem("X", 1, Money(200))], "TX")[1] == Money(13)


def test_tax_rounds_once_on_subtotal():
    # 0.0625 * 8 = 0.5 cents per line; 1 cent on the 16-cent subtotal
    items = [LineItem("X", 1, Money(8)), LineItem("Y", 1, Money(8))]
    assert compute_totals(items, "TX")[1] == Money(1)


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
