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


@pytest.mark.parametrize("region", ["NY", "CA", "TX", "OR"])
@pytest.mark.parametrize("cart", [
    {"MUG-TI": 1, "SOCK-W": 1},
    {"TENT-2P": 1, "MUG-TI": 3, "SOCK-W": 7, "LAMP-H": 1},
    {"LAMP-H": 2},
])
def test_receipt_total_matches_charge(store, region, cart):
    o = place_order(store, "c1", cart, region, now=NOON)
    assert f"Total  {o.total}" in render_receipt(o).splitlines()


def test_tax_rounded_once_half_up(store):
    # 10.00 * 7.25% = 0.725 -> 0.73; float round() gives 0.72
    store.add_product(Product("TEN", "Ten dollar item", Money(1000), stock=1))
    assert place_order(store, "c1", {"TEN": 1}, "CA", now=NOON).tax == Money(73)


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
