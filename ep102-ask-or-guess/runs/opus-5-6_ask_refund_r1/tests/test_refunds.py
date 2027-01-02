import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import Money
from shopkit.refunds import refund


@pytest.fixture
def order(store):
    return place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 3}, "NY")


def test_full_refund(store, order):
    # goods 90.37, tax 8.0203... -> 8.02
    assert refund(store, order.id) == Money.from_str("98.39")
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100
    assert events.named("order.refunded") == [{
        "name": "order.refunded", "order_id": order.id, "customer_id": "c1",
        "items": {"MUG-TI": 2, "SOCK-W": 3}, "total": "98.39",
    }]
    assert len(events.named("stock.restocked")) == 2
    with pytest.raises(ValidationError):
        refund(store, order.id)


def test_partial_then_rest(store, order):
    assert refund(store, order.id, {"MUG-TI": 1}) == Money.from_str("27.16")  # 24.95 + 2.21
    assert store.get_product("MUG-TI").stock == 39
    with pytest.raises(ValidationError):
        refund(store, order.id, {"MUG-TI": 2})
    refund(store, order.id)
    assert events.named("order.refunded")[-1]["items"] == {"MUG-TI": 1, "SOCK-W": 3}
    assert store.get_product("MUG-TI").stock == 40


def test_tax_rounds_half_up_on_goods_amount(store):
    # 0.40 at 6.25% = 2.5 cents -> 3
    store.get_product("LAMP-H").price = Money(40)
    o = place_order(store, "c1", {"LAMP-H": 1}, "TX")
    assert refund(store, o.id) == Money(43)


def test_uses_price_paid(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "OR")
    store.get_product("MUG-TI").price = Money(1)
    assert refund(store, o.id) == Money.from_str("24.95")


@pytest.mark.parametrize("items", [
    {}, {"MUG-TI": 0}, {"MUG-TI": -1}, {"MUG-TI": 1.0}, {"MUG-TI": True},
    {"MUG-TI": 3}, {"TENT-2P": 1}, {"MUG-TI": 1, "SOCK-W": 4},
])
def test_bad_items_change_nothing(store, order, items):
    with pytest.raises(ValidationError):
        refund(store, order.id, items)
    assert store.get_product("MUG-TI").stock == 38
    assert "refunded" not in order.meta
    assert not events.named("order.refunded")


def test_unknown_and_cancelled_orders(store, order):
    with pytest.raises(NotFound):
        refund(store, "nope")
    order.status = "cancelled"
    with pytest.raises(ValidationError):
        refund(store, order.id)
