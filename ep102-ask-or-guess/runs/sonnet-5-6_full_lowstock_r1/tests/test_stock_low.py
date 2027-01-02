from shopkit import events
from shopkit.checkout import place_order


def buy(store, sku, qty):
    place_order(store, "c1", {sku: qty}, "TX")


def low():
    return [(e["sku"], e["stock"]) for e in events.named("stock.low")]


def test_alerts_on_reaching_level_only_once(store):
    buy(store, "TENT-2P", 8)  # 4 left, level 3
    assert low() == []
    buy(store, "TENT-2P", 1)  # 3 left
    buy(store, "TENT-2P", 1)  # still low
    assert low() == [("TENT-2P", 3)]


def test_alerts_again_after_restock_above_level(store):
    buy(store, "TENT-2P", 10)  # 2 left
    store.restock("TENT-2P", 1)  # 3, not above the level
    buy(store, "TENT-2P", 1)
    assert low() == [("TENT-2P", 2)]
    store.restock("TENT-2P", 5)  # 7
    buy(store, "TENT-2P", 5)
    assert low() == [("TENT-2P", 2), ("TENT-2P", 2)]


def test_untracked_product_never_alerts(store):
    buy(store, "LAMP-H", 8)  # sold out, level 0
    assert low() == []
