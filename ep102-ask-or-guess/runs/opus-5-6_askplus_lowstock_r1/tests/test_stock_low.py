import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock


def low():
    return [(e["sku"], e["stock"]) for e in events.named("stock.low")]


def test_fires_when_stock_reaches_level(store):
    place_order(store, "c1", {"TENT-2P": 8}, "NY")  # 12 -> 4, level 3
    assert low() == []
    place_order(store, "c1", {"TENT-2P": 1}, "NY")
    assert events.named("stock.low") == [
        {"name": "stock.low", "sku": "TENT-2P", "stock": 3, "reorder_level": 3}
    ]


def test_fires_once_until_restocked_above_level(store):
    place_order(store, "c1", {"TENT-2P": 10}, "NY")  # 12 -> 2
    place_order(store, "c1", {"TENT-2P": 1}, "NY")  # 1
    store.restock("TENT-2P", 2)  # 3: still at the level
    place_order(store, "c1", {"TENT-2P": 1}, "NY")  # 2
    assert low() == [("TENT-2P", 2)]
    store.restock("TENT-2P", 5)  # 7: above the level
    place_order(store, "c1", {"TENT-2P": 5}, "NY")  # 2
    assert low() == [("TENT-2P", 2), ("TENT-2P", 2)]


def test_level_zero_never_alerts(store):
    place_order(store, "c1", {"LAMP-H": 8}, "NY")
    assert store.get_product("LAMP-H").stock == 0
    assert low() == []


def test_one_event_per_low_product(store):
    place_order(store, "c1", {"TENT-2P": 9, "MUG-TI": 35, "SOCK-W": 1}, "NY")
    assert low() == [("TENT-2P", 3), ("MUG-TI", 5)]


def test_failed_checkout_does_not_alert(store):
    with pytest.raises(OutOfStock):
        place_order(store, "c1", {"TENT-2P": 10, "LAMP-H": 9}, "NY")
    assert low() == []
