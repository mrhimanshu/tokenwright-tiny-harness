from decimal import Decimal

import pytest
from shopkit import config, events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import Money
from shopkit.refunds import refund


@pytest.fixture
def order(store):
    return place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 3}, "NY")


def test_full_refund(store, order):
    assert refund(store, order.id) == order.total
    assert order.status == "refunded"
    assert events.named("order.refunded") == [{
        "name": "order.refunded",
        "order_id": order.id,
        "customer_id": "c1",
        "items": {"MUG-TI": 2, "SOCK-W": 3},
        "amount": order.total.plain(),
        "fully_refunded": True,
    }]
    assert store.get_product("MUG-TI").stock == 38  # refunding does not restock


def test_partial_refund_includes_tax(store, order):
    # 24.95 plus 8.875% tax
    assert refund(store, order.id, {"MUG-TI": 1}) == Money.from_str("27.16")
    assert order.status == "placed"
    assert events.named("order.refunded")[0]["fully_refunded"] is False


def test_partial_refunds_add_up_to_total(store, order):
    paid_back = Money.zero()
    for sku in ("SOCK-W", "MUG-TI", "SOCK-W", "MUG-TI"):
        paid_back += refund(store, order.id, {sku: 1})
    paid_back += refund(store, order.id)
    assert paid_back == order.total
    assert order.status == "refunded"


def test_uses_price_and_tax_charged_at_checkout(store, order, monkeypatch):
    store.get_product("MUG-TI").price = Money.from_str("99.00")
    monkeypatch.setitem(config.TAX_RATES, "NY", Decimal("0.5"))
    assert refund(store, order.id) == order.total


@pytest.mark.parametrize("items", [
    {}, ["MUG-TI"], {"TENT-2P": 1}, {"MUG-TI": 0}, {"MUG-TI": -1},
    {"MUG-TI": 1.5}, {"MUG-TI": True}, {"MUG-TI": 3}, {"SOCK-W": 1, "MUG-TI": 3},
])
def test_bad_items_change_nothing(store, order, items):
    with pytest.raises(ValidationError):
        refund(store, order.id, items)
    assert events.named("order.refunded") == []
    assert refund(store, order.id) == order.total


def test_cannot_refund_twice(store, order):
    refund(store, order.id, {"MUG-TI": 2})
    with pytest.raises(ValidationError):
        refund(store, order.id, {"MUG-TI": 1})
    refund(store, order.id)
    with pytest.raises(ValidationError):
        refund(store, order.id)
    assert len(events.named("order.refunded")) == 2


def test_unknown_and_cancelled_orders(store, order):
    with pytest.raises(NotFound):
        refund(store, "nope")
    order.status = "cancelled"
    with pytest.raises(ValidationError):
        refund(store, order.id)
