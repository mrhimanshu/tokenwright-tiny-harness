from shopkit import events
from shopkit.checkout import place_order


def buy(store, sku, qty):
    place_order(store, "c1", {sku: qty}, "OR")


def low():
    return events.named("stock.low")


def test_fires_when_stock_reaches_level(store):
    buy(store, "TENT-2P", 8)  # 4 left, level 3
    assert low() == []
    buy(store, "TENT-2P", 1)
    assert low() == [{"name": "stock.low", "sku": "TENT-2P", "stock": 3}]


def test_no_repeat_while_low(store):
    buy(store, "TENT-2P", 10)
    buy(store, "TENT-2P", 1)
    assert len(low()) == 1


def test_fires_again_after_restock_above_level(store):
    buy(store, "TENT-2P", 10)  # 2 left
    store.restock("TENT-2P", 5)  # 7
    buy(store, "TENT-2P", 5)  # 2
    assert [e["stock"] for e in low()] == [2, 2]


def test_restock_not_above_level_does_not_rearm(store):
    buy(store, "TENT-2P", 10)  # 2 left
    store.restock("TENT-2P", 1)  # 3, still at level
    buy(store, "TENT-2P", 1)
    assert len(low()) == 1


def test_level_zero_never_alerts(store):
    buy(store, "LAMP-H", 8)
    assert low() == []


def test_only_crossing_products_in_cart_alert(store):
    place_order(store, "c1", {"TENT-2P": 9, "MUG-TI": 1, "SOCK-W": 80}, "OR")
    assert [(e["sku"], e["stock"]) for e in low()] == [("TENT-2P", 3), ("SOCK-W", 20)]
