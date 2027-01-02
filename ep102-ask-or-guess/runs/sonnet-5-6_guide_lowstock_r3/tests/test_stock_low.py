import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock


def buy(store, cart):
    return place_order(store, "c1", cart, "OR")


def test_fires_on_reaching_level_with_payload(store):
    buy(store, {"TENT-2P": 8})  # 4 left, level 3
    assert events.named("stock.low") == []
    o = buy(store, {"TENT-2P": 1})
    [event] = events.named("stock.low")
    assert event["sku"] == "TENT-2P"
    assert event["product_name"] == "2-person tent"
    assert event["stock"] == 3
    assert event["reorder_level"] == 3
    assert event["order_id"] == o.id


def test_no_repeat_until_restocked_above_level(store):
    buy(store, {"TENT-2P": 10})
    buy(store, {"TENT-2P": 1})
    assert len(events.named("stock.low")) == 1
    store.restock("TENT-2P", 10)
    buy(store, {"TENT-2P": 8})
    assert len(events.named("stock.low")) == 2


def test_one_event_per_product_that_crosses(store):
    buy(store, {"TENT-2P": 10, "MUG-TI": 35, "SOCK-W": 1})
    assert [e["sku"] for e in events.named("stock.low")] == ["TENT-2P", "MUG-TI"]


def test_zero_level_fires_when_sold_out(store):
    buy(store, {"LAMP-H": 7})
    assert events.named("stock.low") == []
    buy(store, {"LAMP-H": 1})
    assert events.named("stock.low")[0]["stock"] == 0


def test_failed_checkout_emits_nothing(store):
    with pytest.raises(OutOfStock):
        buy(store, {"TENT-2P": 10, "LAMP-H": 9})
    assert events.EVENTS == []
