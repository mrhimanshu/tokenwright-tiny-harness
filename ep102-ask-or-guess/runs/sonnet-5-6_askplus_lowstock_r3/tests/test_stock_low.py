import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock


def buy(store, cart):
    return place_order(store, "c1", cart, "OR")


def test_reaching_reorder_level_emits(store):
    buy(store, {"TENT-2P": 9})
    assert events.named("stock.low") == [
        {"name": "stock.low", "sku": "TENT-2P", "stock": 3, "reorder_level": 3}
    ]


def test_above_level_does_not_emit(store):
    buy(store, {"TENT-2P": 8})
    assert events.named("stock.low") == []


def test_emits_once_until_restocked_above_level(store):
    buy(store, {"TENT-2P": 10})  # 2 left: emits
    buy(store, {"TENT-2P": 1})  # still low
    store.restock("TENT-2P", 2)  # 3: not above the level
    buy(store, {"TENT-2P": 1})
    assert len(events.named("stock.low")) == 1
    store.restock("TENT-2P", 5)  # 7: above the level
    buy(store, {"TENT-2P": 4})
    assert len(events.named("stock.low")) == 2


def test_untracked_product_never_emits(store):
    buy(store, {"LAMP-H": 8})
    assert events.named("stock.low") == []


def test_only_crossing_products_emit(store):
    buy(store, {"TENT-2P": 9, "MUG-TI": 1, "SOCK-W": 75})
    assert [e["sku"] for e in events.named("stock.low")] == ["TENT-2P", "SOCK-W"]


def test_failed_checkout_emits_nothing(store):
    with pytest.raises(OutOfStock):
        buy(store, {"TENT-2P": 9, "LAMP-H": 9})
    assert events.EVENTS == []
