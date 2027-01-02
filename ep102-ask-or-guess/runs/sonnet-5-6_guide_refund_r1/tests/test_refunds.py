from datetime import datetime, timezone
from decimal import Decimal

import pytest

from shopkit import config, events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import Money, total
from shopkit.refunds import refund

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)
CART = {"MUG-TI": 3, "SOCK-W": 2, "LAMP-H": 1}


def order_for(store, cart=CART):
    return place_order(store, "c1", cart, "NY", now=NOON)


def test_full_refund(store):
    o = order_for(store)
    assert refund(store, o.id) == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert len(events.named("stock.restocked")) == 3
    [e] = events.named("order.refunded")
    assert (e["amount"], e["items"], e["status"]) == (o.total.plain(), CART, "refunded")


def test_unit_by_unit_adds_up_to_amount_paid_even_if_rate_changes(store, monkeypatch):
    o = order_for(store)
    monkeypatch.setitem(config.TAX_RATES, "NY", Decimal("0.5"))
    amounts = [refund(store, o.id, {sku: 1}) for sku, qty in CART.items() for _ in range(qty)]
    assert total(amounts) == o.total
    assert o.status == "refunded"


def test_partial_then_rest(store):
    o = order_for(store)
    first = refund(store, o.id, {"MUG-TI": 1})
    assert first == Money.from_str("27.16")  # 24.95 + 8.875% tax
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 38
    assert first + refund(store, o.id) == o.total
    assert o.status == "refunded"


@pytest.mark.parametrize("items", [
    {}, {"MUG-TI": 0}, {"MUG-TI": -1}, {"MUG-TI": 1.5}, {"MUG-TI": 4},
    {"TENT-2P": 1}, {"MUG-TI": 1, "SOCK-W": 3},
])
def test_invalid_request_changes_nothing(store, items):
    o = order_for(store)
    events.clear()
    with pytest.raises(ValidationError):
        refund(store, o.id, items)
    assert o.status == "placed" and o.meta == {}
    assert store.get_product("MUG-TI").stock == 37
    assert events.EVENTS == []


def test_cannot_refund_twice_or_cancelled_or_unknown(store):
    o = order_for(store)
    refund(store, o.id)
    with pytest.raises(ValidationError):
        refund(store, o.id)
    cancelled = order_for(store)
    cancelled.status = "cancelled"
    with pytest.raises(ValidationError):
        refund(store, cancelled.id)
    with pytest.raises(NotFound):
        refund(store, "nope")
