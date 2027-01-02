import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock


def buy(store, cart):
    return place_order(store, "c1", cart, "OR")


def test_no_alert_above_level(store):
    buy(store, {"TENT-2P": 8})  # 12 -> 4, level 3
    assert events.named("stock.low") == []


def test_alert_on_reaching_level_with_payload(store):
    o = buy(store, {"TENT-2P": 9})  # 12 -> 3
    assert events.named("stock.low") == [{
        "name": "stock.low", "sku": "TENT-2P", "product_name": "2-person tent",
        "stock": 3, "reorder_level": 3, "order_id": o.id,
    }]


def test_no_repeat_until_restocked_above_level(store):
    buy(store, {"TENT-2P": 10})  # 12 -> 2, alert
    buy(store, {"TENT-2P": 1})   # 1, no repeat
    store.restock("TENT-2P", 1)  # 2, still low
    buy(store, {"TENT-2P": 1})   # 1, no repeat
    assert len(events.named("stock.low")) == 1
    store.restock("TENT-2P", 5)  # 6, re-armed
    buy(store, {"TENT-2P": 3})   # 3, alert
    assert len(events.named("stock.low")) == 2


def test_zero_level_alerts_on_sell_out(store):
    buy(store, {"LAMP-H": 8})
    assert [e["sku"] for e in events.named("stock.low")] == ["LAMP-H"]


def test_one_alert_per_low_product(store):
    buy(store, {"TENT-2P": 9, "MUG-TI": 30, "SOCK-W": 1})
    assert [e["sku"] for e in events.named("stock.low")] == ["TENT-2P", "MUG-TI"]


def test_failed_checkout_does_not_alert(store):
    with pytest.raises(OutOfStock):
        buy(store, {"TENT-2P": 9, "LAMP-H": 9})
    assert events.named("stock.low") == []
