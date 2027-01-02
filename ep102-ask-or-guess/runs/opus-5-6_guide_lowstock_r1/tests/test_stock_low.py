import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock, ValidationError


def buy(store, cart, region="OR"):
    return place_order(store, "c1", cart, region)


def test_no_alert_above_level(store):
    buy(store, {"TENT-2P": 8})  # 12 -> 4, level 3
    assert events.named("stock.low") == []


def test_alert_when_stock_reaches_level(store):
    o = buy(store, {"TENT-2P": 9})
    assert events.named("stock.low") == [
        {"name": "stock.low", "sku": "TENT-2P", "stock": 3, "reorder_level": 3, "order_id": o.id}
    ]
    assert [e["name"] for e in events.EVENTS] == ["order.placed", "stock.low"]


def test_alert_when_order_jumps_past_level(store):
    buy(store, {"TENT-2P": 11})
    assert [e["stock"] for e in events.named("stock.low")] == [1]


def test_no_repeat_while_still_low(store):
    buy(store, {"TENT-2P": 9})
    buy(store, {"TENT-2P": 1})
    store.restock("TENT-2P", 1)  # 2 -> 3, still low
    buy(store, {"TENT-2P": 1})
    assert len(events.named("stock.low")) == 1


def test_alerts_again_after_restock_above_level(store):
    buy(store, {"TENT-2P": 9})
    store.restock("TENT-2P", 10)
    buy(store, {"TENT-2P": 10})
    assert len(events.named("stock.low")) == 2


def test_one_alert_per_low_product(store):
    buy(store, {"TENT-2P": 9, "MUG-TI": 30, "SOCK-W": 1})
    assert [e["sku"] for e in events.named("stock.low")] == ["TENT-2P", "MUG-TI"]


def test_zero_level_alerts_on_sell_out(store):
    buy(store, {"LAMP-H": 7})
    assert events.named("stock.low") == []
    buy(store, {"LAMP-H": 1})
    assert [e["stock"] for e in events.named("stock.low")] == [0]


def test_failed_checkout_does_not_alert(store):
    with pytest.raises(OutOfStock):
        buy(store, {"TENT-2P": 9, "LAMP-H": 9})
    with pytest.raises(ValidationError):
        buy(store, {"TENT-2P": 9}, region="ZZ")
    assert events.EVENTS == []
