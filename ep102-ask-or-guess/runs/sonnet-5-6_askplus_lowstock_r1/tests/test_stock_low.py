from shopkit import events
from shopkit.checkout import place_order


def buy(store, sku, qty):
    place_order(store, "c1", {sku: qty}, "OR")


def low():
    return events.named("stock.low")


def test_fires_on_reaching_level(store):
    buy(store, "TENT-2P", 8)  # 4 left, level 3
    assert low() == []
    buy(store, "TENT-2P", 1)
    assert low() == [{"name": "stock.low", "sku": "TENT-2P", "stock": 3}]


def test_no_repeat_until_restocked_above_level(store):
    buy(store, "TENT-2P", 10)
    buy(store, "TENT-2P", 1)
    assert len(low()) == 1
    store.restock("TENT-2P", 2)  # 3 left, still low
    buy(store, "TENT-2P", 1)
    assert len(low()) == 1
    store.restock("TENT-2P", 5)  # 7 left
    buy(store, "TENT-2P", 4)
    assert len(low()) == 2


def test_untracked_product_never_alerts(store):
    buy(store, "LAMP-H", 8)
    assert low() == []


def test_one_event_per_product_that_went_low(store):
    place_order(store, "c1", {"TENT-2P": 9, "MUG-TI": 30, "SOCK-W": 1}, "OR")
    assert [(e["sku"], e["stock"]) for e in low()] == [("TENT-2P", 3), ("MUG-TI", 10)]
