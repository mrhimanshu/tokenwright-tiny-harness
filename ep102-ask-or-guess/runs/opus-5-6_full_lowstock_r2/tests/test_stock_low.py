import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock


def low():
    return [(e["sku"], e["stock"]) for e in events.named("stock.low")]


def test_alerts_at_level_but_not_above(store):
    place_order(store, "c1", {"TENT-2P": 8}, "NY")  # 12 -> 4
    assert low() == []
    place_order(store, "c1", {"TENT-2P": 1}, "NY")  # 4 -> 3
    assert low() == [("TENT-2P", 3)]


def test_alerts_when_dropping_past_level(store):
    place_order(store, "c1", {"TENT-2P": 12}, "NY")
    assert low() == [("TENT-2P", 0)]


def test_no_repeat_until_restocked_above_level(store):
    place_order(store, "c1", {"TENT-2P": 10}, "NY")  # 12 -> 2
    place_order(store, "c1", {"TENT-2P": 1}, "NY")  # 2 -> 1
    store.restock("TENT-2P", 2)  # back to 3: still low
    place_order(store, "c1", {"TENT-2P": 1}, "NY")  # 3 -> 2
    assert low() == [("TENT-2P", 2)]
    store.restock("TENT-2P", 5)  # 7
    place_order(store, "c1", {"TENT-2P": 4}, "NY")  # 7 -> 3
    assert low() == [("TENT-2P", 2), ("TENT-2P", 3)]


def test_untracked_product_never_alerts(store):
    place_order(store, "c1", {"LAMP-H": 8}, "NY")
    assert low() == []


def test_each_product_in_cart_checked(store):
    place_order(store, "c1", {"TENT-2P": 9, "SOCK-W": 1, "MUG-TI": 35}, "NY")
    assert low() == [("TENT-2P", 3), ("MUG-TI", 5)]


def test_failed_order_does_not_alert(store):
    with pytest.raises(OutOfStock):
        place_order(store, "c1", {"TENT-2P": 10, "LAMP-H": 9}, "NY")
    assert low() == []
