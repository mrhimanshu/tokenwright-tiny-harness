import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock


def buy(store, cart):
    return place_order(store, "c1", cart, "OR")


def test_emits_when_stock_reaches_level(store):
    buy(store, {"TENT-2P": 9})  # 12 -> 3, level 3
    assert events.named("stock.low") == [
        {"name": "stock.low", "sku": "TENT-2P", "stock": 3, "reorder_level": 3}
    ]


def test_silent_above_level(store):
    buy(store, {"TENT-2P": 8})  # 12 -> 4
    assert events.named("stock.low") == []


def test_once_per_crossing_and_rearms_after_restock(store):
    buy(store, {"TENT-2P": 10})
    buy(store, {"TENT-2P": 1})
    assert len(events.named("stock.low")) == 1
    store.restock("TENT-2P", 10)  # 1 -> 11
    buy(store, {"TENT-2P": 8})  # 11 -> 3
    assert len(events.named("stock.low")) == 2


def test_restock_to_level_does_not_rearm(store):
    buy(store, {"TENT-2P": 10})  # 12 -> 2
    store.restock("TENT-2P", 1)  # 2 -> 3, not above the level
    buy(store, {"TENT-2P": 1})
    assert len(events.named("stock.low")) == 1


def test_level_zero_never_alerts(store):
    buy(store, {"LAMP-H": 8})
    assert events.named("stock.low") == []


def test_one_event_per_low_product(store):
    buy(store, {"TENT-2P": 9, "MUG-TI": 30, "SOCK-W": 1})
    assert [e["sku"] for e in events.named("stock.low")] == ["TENT-2P", "MUG-TI"]


def test_failed_order_emits_nothing(store):
    with pytest.raises(OutOfStock):
        buy(store, {"TENT-2P": 9, "LAMP-H": 9})
    assert events.EVENTS == []
