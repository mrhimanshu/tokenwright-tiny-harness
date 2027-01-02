import pytest
from shopkit import config, events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import Money
from shopkit.refunds import refund


def test_full_refund(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "NY")
    assert refund(store, o.id) == o.total
    assert store.get_order(o.id).status == "refunded"
    assert events.named("order.refunded") == [{
        "name": "order.refunded", "order_id": o.id, "customer_id": "c1",
        "items": {"MUG-TI": 2, "SOCK-W": 1}, "amount": o.total.plain(),
    }]
    assert store.get_product("MUG-TI").stock == 38  # refund alone doesn't restock


def test_partial_refund_includes_tax(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX")
    assert refund(store, o.id, {"MUG-TI": 1}) == Money.from_str("26.51")  # 24.95 + 1.56
    assert o.status == "placed"


def test_partials_add_up_to_what_was_charged(store, monkeypatch):
    o = place_order(store, "c1", {"LAMP-H": 5, "SOCK-W": 3}, "NY")
    monkeypatch.setitem(config.TAX_RATES, "NY", "0.5")  # later rate changes don't matter
    refunded = Money.zero()
    for sku in ["LAMP-H", "SOCK-W", "LAMP-H", "LAMP-H"]:
        refunded += refund(store, o.id, {sku: 1})
    refunded += refund(store, o.id)
    assert refunded == o.total
    assert o.status == "refunded"


def test_cannot_refund_twice(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY")
    refund(store, o.id, {"MUG-TI": 1})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 2})
    refund(store, o.id)
    with pytest.raises(ValidationError):
        refund(store, o.id)


@pytest.mark.parametrize("items", [
    {}, {"SOCK-W": 1}, {"MUG-TI": 0}, {"MUG-TI": -1}, {"MUG-TI": 1.5}, {"MUG-TI": 3},
    {"MUG-TI": 1, "SOCK-W": 1},
])
def test_bad_items_change_nothing(store, items):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY")
    with pytest.raises(ValidationError):
        refund(store, o.id, items)
    assert o.meta == {} and o.status == "placed"
    assert not events.named("order.refunded")


def test_unknown_and_cancelled_orders(store):
    with pytest.raises(NotFound):
        refund(store, "nope")
    o = place_order(store, "c1", {"MUG-TI": 1}, "NY")
    o.status = "cancelled"
    with pytest.raises(ValidationError):
        refund(store, o.id)
