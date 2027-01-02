import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock, ValidationError


def buy(store, cart, region="OR"):
    return place_order(store, "c1", cart, region)


def low_skus():
    return [e["sku"] for e in events.named("stock.low")]


def test_fires_on_reaching_level_with_payload(store):
    buy(store, {"TENT-2P": 8})  # 12 -> 4, level 3
    assert low_skus() == []
    o = buy(store, {"TENT-2P": 1})
    assert events.named("stock.low") == [{
        "name": "stock.low", "sku": "TENT-2P", "product_name": "2-person tent",
        "stock": 3, "reorder_level": 3, "order_id": o.id,
    }]


def test_fires_when_one_order_jumps_past_level(store):
    buy(store, {"TENT-2P": 11})
    assert [e["stock"] for e in events.named("stock.low")] == [1]


def test_no_repeat_until_restocked_above_level(store):
    buy(store, {"TENT-2P": 9})
    buy(store, {"TENT-2P": 1})
    store.restock("TENT-2P", 1)  # only back to the level, still low
    buy(store, {"TENT-2P": 1})
    assert low_skus() == ["TENT-2P"]
    store.restock("TENT-2P", 10)
    buy(store, {"TENT-2P": 9})
    assert low_skus() == ["TENT-2P", "TENT-2P"]


def test_only_low_products_in_cart_alert(store):
    buy(store, {"TENT-2P": 9, "SOCK-W": 1, "MUG-TI": 30})
    assert low_skus() == ["TENT-2P", "MUG-TI"]


def test_zero_level_alerts_on_selling_out(store):
    buy(store, {"LAMP-H": 7})
    assert low_skus() == []
    buy(store, {"LAMP-H": 1})
    assert low_skus() == ["LAMP-H"]


def test_failed_checkout_does_not_alert(store):
    with pytest.raises(OutOfStock):
        buy(store, {"TENT-2P": 10, "LAMP-H": 9})
    with pytest.raises(ValidationError):
        buy(store, {"TENT-2P": 10}, region="ZZ")
    assert low_skus() == []
