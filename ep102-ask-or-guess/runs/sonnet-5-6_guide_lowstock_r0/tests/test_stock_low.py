import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock


def buy(store, sku, qty):
    return place_order(store, "c1", {sku: qty}, "OR")


def test_fires_on_reaching_reorder_level(store):
    buy(store, "TENT-2P", 8)  # 12 -> 4, level 3
    assert events.named("stock.low") == []
    o = buy(store, "TENT-2P", 1)  # 4 -> 3
    [e] = events.named("stock.low")
    assert e["sku"] == "TENT-2P"
    assert e["product_name"] == "2-person tent"
    assert (e["stock"], e["reorder_level"], e["order_id"]) == (3, 3, o.id)


def test_no_repeat_until_restocked_above_level(store):
    buy(store, "TENT-2P", 10)  # 12 -> 2, jumps past the level
    buy(store, "TENT-2P", 1)
    assert len(events.named("stock.low")) == 1
    store.restock("TENT-2P", 10)  # 1 -> 11
    buy(store, "TENT-2P", 8)  # 11 -> 3
    assert len(events.named("stock.low")) == 2


def test_zero_level_fires_on_sellout(store):
    buy(store, "LAMP-H", 7)
    assert events.named("stock.low") == []
    buy(store, "LAMP-H", 1)
    assert [e["stock"] for e in events.named("stock.low")] == [0]


def test_failed_order_emits_nothing(store):
    with pytest.raises(OutOfStock):
        place_order(store, "c1", {"TENT-2P": 10, "LAMP-H": 9}, "OR")
    assert events.EVENTS == []
