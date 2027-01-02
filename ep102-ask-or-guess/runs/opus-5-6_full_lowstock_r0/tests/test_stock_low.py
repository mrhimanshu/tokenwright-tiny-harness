import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock


def low():
    return [(e["sku"], e["stock"]) for e in events.named("stock.low")]


def test_alerts_once_on_reaching_level(store):
    place_order(store, "c1", {"TENT-2P": 8}, "NY")  # 12 -> 4, still above 3
    assert low() == []
    place_order(store, "c1", {"TENT-2P": 1}, "NY")
    assert low() == [("TENT-2P", 3)]
    place_order(store, "c1", {"TENT-2P": 1}, "NY")
    assert low() == [("TENT-2P", 3)]


def test_alerts_again_only_after_restock_above_level(store):
    place_order(store, "c1", {"TENT-2P": 11}, "NY")  # 1 left
    store.restock("TENT-2P", 2)  # 3: at the level, not above it
    place_order(store, "c1", {"TENT-2P": 1}, "NY")
    assert low() == [("TENT-2P", 1)]
    store.restock("TENT-2P", 5)  # 7
    place_order(store, "c1", {"TENT-2P": 5}, "NY")
    assert low() == [("TENT-2P", 1), ("TENT-2P", 2)]


def test_untracked_product_never_alerts(store):
    place_order(store, "c1", {"LAMP-H": 8}, "NY")
    assert low() == []


def test_each_product_in_cart_checked(store):
    place_order(store, "c1", {"TENT-2P": 10, "SOCK-W": 1, "MUG-TI": 30}, "NY")
    assert low() == [("TENT-2P", 2), ("MUG-TI", 10)]


def test_failed_order_does_not_alert(store):
    with pytest.raises(OutOfStock):
        place_order(store, "c1", {"TENT-2P": 10, "LAMP-H": 9}, "NY")
    assert low() == []
