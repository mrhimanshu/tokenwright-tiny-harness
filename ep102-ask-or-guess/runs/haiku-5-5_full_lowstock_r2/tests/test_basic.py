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


def _low_stock_store(stock, reorder_level):
    from shopkit.store import Store
    from shopkit.models import Product
    s = Store()
    s.add_product(Product("TEST", "Test", Money(100), stock=stock, reorder_level=reorder_level))
    return s


def test_stock_low_fires_on_crossing_only(monkeypatch):
    events.clear()
    s = _low_stock_store(stock=5, reorder_level=3)
    place_order(s, "c1", {"TEST": 1}, "NY", now=NOON)  # 5 -> 4, above level
    assert events.named("stock.low") == []
    place_order(s, "c1", {"TEST": 1}, "NY", now=NOON)  # 4 -> 3, crosses
    assert events.named("stock.low") == [{"name": "stock.low", "sku": "TEST", "stock": 3}]
    place_order(s, "c1", {"TEST": 1}, "NY", now=NOON)  # 3 -> 2, still low: no repeat
    assert len(events.named("stock.low")) == 1


def test_stock_low_rearms_after_restock():
    events.clear()
    s = _low_stock_store(stock=3, reorder_level=3)
    s.restock("TEST", 5)  # 8, above level
    place_order(s, "c1", {"TEST": 6}, "NY", now=NOON)  # 8 -> 2, crosses
    assert len(events.named("stock.low")) == 1
    assert events.named("stock.low")[0]["stock"] == 2


def test_stock_low_never_for_untracked():
    events.clear()
    s = _low_stock_store(stock=5, reorder_level=0)
    place_order(s, "c1", {"TEST": 5}, "NY", now=NOON)  # down to 0, but untracked
    assert events.named("stock.low") == []


def test_reports(store):
    o = place_order(store, "c1", {"SOCK-W": 1}, "OR", now=NOON)
    assert daily_sales(store, date(2027, 1, 14)) == (1, o.total)
    assert monthly_sales(store, 2027, 1) == (1, o.total)
