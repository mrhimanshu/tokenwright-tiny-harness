import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock, ValidationError


def low_skus():
    return [e["sku"] for e in events.named("stock.low")]


def test_no_alert_above_level(store):
    place_order(store, "c1", {"TENT-2P": 8}, "OR")  # 12 -> 4, level 3
    assert low_skus() == []


def test_alert_on_reaching_level_exactly(store):
    o = place_order(store, "c1", {"TENT-2P": 9}, "OR")
    assert events.named("stock.low") == [
        {"name": "stock.low", "sku": "TENT-2P", "stock": 3, "reorder_level": 3, "order_id": o.id}
    ]
    assert [e["name"] for e in events.EVENTS] == ["order.placed", "stock.low"]


def test_alert_when_jumping_past_level(store):
    place_order(store, "c1", {"TENT-2P": 11}, "OR")
    assert events.named("stock.low")[0]["stock"] == 1


def test_no_repeat_while_still_low(store):
    place_order(store, "c1", {"TENT-2P": 9}, "OR")
    place_order(store, "c1", {"TENT-2P": 1}, "OR")
    place_order(store, "c1", {"TENT-2P": 2}, "OR")
    assert low_skus() == ["TENT-2P"]


def test_alerts_again_after_restock_above_level(store):
    place_order(store, "c1", {"TENT-2P": 10}, "OR")
    store.restock("TENT-2P", 10)
    place_order(store, "c1", {"TENT-2P": 9}, "OR")
    assert low_skus() == ["TENT-2P", "TENT-2P"]


def test_one_alert_per_low_product(store):
    place_order(store, "c1", {"TENT-2P": 9, "MUG-TI": 30, "SOCK-W": 1}, "OR")
    assert low_skus() == ["TENT-2P", "MUG-TI"]


def test_zero_level_alerts_on_selling_out(store):
    place_order(store, "c1", {"LAMP-H": 7}, "OR")
    assert low_skus() == []
    place_order(store, "c1", {"LAMP-H": 1}, "OR")
    assert low_skus() == ["LAMP-H"]


def test_failed_checkout_does_not_alert(store):
    with pytest.raises(OutOfStock):
        place_order(store, "c1", {"TENT-2P": 9, "LAMP-H": 9}, "OR")
    with pytest.raises(ValidationError):
        place_order(store, "c1", {"TENT-2P": 9}, "ZZ")
    assert events.EVENTS == []
