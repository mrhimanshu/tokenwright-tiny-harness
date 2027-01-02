from datetime import datetime, timezone
import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError, NotFound
from shopkit.money import Money
from shopkit.refunds import refund

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_full_refund_restocks_and_totals(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "NY", now=NOON)
    goods, tax, total = refund(store, o.id)
    assert goods == o.subtotal
    assert total == o.total
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100
    assert store.get_order(o.id).status == "refunded"
    assert events.named("order.refunded")[0]["order_id"] == o.id


def test_partial_then_rest(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "NY", now=NOON)
    _, _, t1 = refund(store, o.id, {"MUG-TI": 1})
    assert store.get_order(o.id).status == "partially_refunded"
    assert t1 == Money.from_str("24.95").times_rate("0.08875") + Money.from_str("24.95")
    refund(store, o.id)  # everything left
    assert store.get_order(o.id).status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100


def test_refunds_add_up_to_order_total(store):
    o = place_order(store, "c1", {"TENT-2P": 1, "LAMP-H": 3}, "CA", now=NOON)
    refunded = Money.zero()
    refunded = refunded + refund(store, o.id, {"LAMP-H": 1})[2]
    refunded = refunded + refund(store, o.id, {"LAMP-H": 2})[2]
    refunded = refunded + refund(store, o.id, {"TENT-2P": 1})[2]
    assert refunded == o.total
    assert store.get_order(o.id).status == "refunded"


def test_over_refund_rejected_and_no_side_effects(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    refund(store, o.id, {"MUG-TI": 1})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 2})
    assert store.get_product("MUG-TI").stock == 39


def test_bad_input(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "TX", now=NOON)
    with pytest.raises(ValidationError):
        refund(store, o.id, {"SOCK-W": 1})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 0})
    with pytest.raises(ValidationError):
        refund(store, o.id, {})
    with pytest.raises(NotFound):
        refund(store, "nope")


def test_already_fully_refunded(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "TX", now=NOON)
    refund(store, o.id)
    with pytest.raises(ValidationError):
        refund(store, o.id)
