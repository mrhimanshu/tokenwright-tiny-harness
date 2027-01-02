import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock


def buy(store, cart):
    return place_order(store, "c1", cart, "OR")


def test_fires_on_reaching_level(store):
    buy(store, {"TENT-2P": 8})  # 4 left, level 3
    assert events.named("stock.low") == []
    o = buy(store, {"TENT-2P": 1})
    assert events.named("stock.low") == [{
        "name": "stock.low", "sku": "TENT-2P", "product_name": "2-person tent",
        "stock": 3, "reorder_level": 3, "order_id": o.id,
    }]


def test_no_repeat_until_restocked_above_level(store):
    buy(store, {"TENT-2P": 10})  # 2 left: jumps past the level
    buy(store, {"TENT-2P": 1})
    assert len(events.named("stock.low")) == 1
    store.restock("TENT-2P", 1)  # 2: still low
    buy(store, {"TENT-2P": 1})
    assert len(events.named("stock.low")) == 1
    store.restock("TENT-2P", 5)  # 6: above level, re-armed
    buy(store, {"TENT-2P": 3})
    assert len(events.named("stock.low")) == 2


def test_level_zero_fires_on_sell_out(store):
    buy(store, {"LAMP-H": 7})
    assert events.named("stock.low") == []
    buy(store, {"LAMP-H": 1})
    assert [e["stock"] for e in events.named("stock.low")] == [0]


def test_one_event_per_low_product(store):
    buy(store, {"TENT-2P": 9, "MUG-TI": 30, "SOCK-W": 1})
    assert [e["sku"] for e in events.named("stock.low")] == ["TENT-2P", "MUG-TI"]


def test_failed_checkout_emits_nothing(store):
    with pytest.raises(OutOfStock):
        buy(store, {"TENT-2P": 10, "LAMP-H": 9})
    assert events.named("stock.low") == []
