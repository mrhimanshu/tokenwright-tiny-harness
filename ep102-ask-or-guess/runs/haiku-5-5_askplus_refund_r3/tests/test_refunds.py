from datetime import datetime, timezone
import pytest
from shopkit import config, events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError, NotFound
from shopkit.money import Money
from shopkit.refunds import refund

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_full_refund(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "TX", now=NOON)
    amount = refund(store, o.id)
    assert amount == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100
    assert events.named("order.refunded")[0]["order_id"] == o.id


def test_partial_refund_goods_plus_tax(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    amount = refund(store, o.id, {"MUG-TI": 1})
    goods = Money.from_str("24.95")
    assert amount == goods + goods.times_rate(config.TAX_RATES["TX"])
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 39


def test_cannot_over_refund(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    refund(store, o.id, {"MUG-TI": 1})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 2})
    # failed call must not have changed anything
    assert store.get_product("MUG-TI").stock == 39
    assert o.status == "partially_refunded"


def test_refund_remaining_then_full_is_rejected(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    refund(store, o.id, {"MUG-TI": 2})
    assert o.status == "refunded"
    with pytest.raises(ValidationError):
        refund(store, o.id)


def test_rejects_unknown_sku_and_bad_qty(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX", now=NOON)
    with pytest.raises(ValidationError):
        refund(store, o.id, {"SOCK-W": 1})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 0})
    with pytest.raises(ValidationError):
        refund(store, o.id, {})


def test_unknown_order(store):
    with pytest.raises(NotFound):
        refund(store, "A9999")
