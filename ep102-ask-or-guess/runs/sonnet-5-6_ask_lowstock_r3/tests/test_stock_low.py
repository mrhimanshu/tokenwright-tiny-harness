from shopkit import events
from shopkit.checkout import place_order


def buy(store, qty, sku="TENT-2P"):  # tent: stock=12, reorder_level=3
    place_order(store, "c1", {sku: qty}, "OR")


def test_no_event_above_level(store):
    buy(store, 8)
    assert events.named("stock.low") == []


def test_fires_once_on_reaching_level(store):
    buy(store, 9)
    buy(store, 1)
    assert events.named("stock.low") == [
        {"name": "stock.low", "sku": "TENT-2P", "stock": 3, "reorder_level": 3}
    ]


def test_fires_again_after_restock(store):
    buy(store, 10)
    store.restock("TENT-2P", 5)
    buy(store, 4)
    assert [e["stock"] for e in events.named("stock.low")] == [2, 3]


def test_zero_reorder_level_fires_on_sell_out(store):
    buy(store, 8, "LAMP-H")
    assert events.named("stock.low")[0]["stock"] == 0
