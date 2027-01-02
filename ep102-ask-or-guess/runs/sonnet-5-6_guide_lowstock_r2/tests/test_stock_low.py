import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock


def buy(store, cart):
    return place_order(store, "c1", cart, "OR")


def low_skus():
    return [e["sku"] for e in events.named("stock.low")]


def test_fires_on_reaching_level(store):
    buy(store, {"TENT-2P": 8})  # 4 left, level 3
    assert low_skus() == []
    buy(store, {"TENT-2P": 1})
    assert events.named("stock.low") == [
        {"name": "stock.low", "sku": "TENT-2P", "product_name": "2-person tent", "stock": 3, "reorder_level": 3}
    ]


def test_no_repeat_while_low(store):
    buy(store, {"TENT-2P": 10})  # jumps past the level
    buy(store, {"TENT-2P": 1})
    buy(store, {"TENT-2P": 1})  # sold out
    assert low_skus() == ["TENT-2P"]


def test_restock_above_level_rearms(store):
    buy(store, {"TENT-2P": 9})
    store.restock("TENT-2P", 5)  # 8
    buy(store, {"TENT-2P": 5})
    assert low_skus() == ["TENT-2P", "TENT-2P"]


def test_level_zero_fires_when_sold_out(store):
    buy(store, {"LAMP-H": 8})
    assert low_skus() == ["LAMP-H"]


def test_only_low_products_alert(store):
    buy(store, {"TENT-2P": 9, "MUG-TI": 1, "LAMP-H": 8})
    assert low_skus() == ["TENT-2P", "LAMP-H"]


def test_failed_checkout_does_not_alert(store):
    with pytest.raises(OutOfStock):
        buy(store, {"TENT-2P": 10, "LAMP-H": 9})
    assert low_skus() == []
    assert store.get_product("TENT-2P").stock == 12
