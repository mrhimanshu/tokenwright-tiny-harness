import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock


def low(sku, stock):
    return {"name": "stock.low", "sku": sku, "stock": stock}


@pytest.mark.parametrize("qty, expected", [
    (8, []),                    # 4 left, above the level
    (9, [low("TENT-2P", 3)]),   # exactly at the level
    (12, [low("TENT-2P", 0)]),  # below the level
])
def test_alert_at_or_below_level(store, qty, expected):
    place_order(store, "c1", {"TENT-2P": qty}, "NY")
    assert events.named("stock.low") == expected


def test_no_repeat_until_restocked_above_level(store):
    place_order(store, "c1", {"TENT-2P": 9}, "NY")   # 3 left: alert
    place_order(store, "c1", {"TENT-2P": 1}, "NY")   # 2 left: still low
    store.restock("TENT-2P", 1)                      # 3: not above the level
    place_order(store, "c1", {"TENT-2P": 1}, "NY")   # 2 left: still low
    assert events.named("stock.low") == [low("TENT-2P", 3)]
    store.restock("TENT-2P", 5)                      # 7: above again
    place_order(store, "c1", {"TENT-2P": 5}, "NY")   # 2 left: alert
    assert events.named("stock.low") == [low("TENT-2P", 3), low("TENT-2P", 2)]


def test_untracked_product_never_alerts(store):
    place_order(store, "c1", {"LAMP-H": 8}, "NY")
    assert store.get_product("LAMP-H").stock == 0
    assert events.named("stock.low") == []


def test_each_product_in_cart_checked(store):
    place_order(store, "c1", {"TENT-2P": 10, "SOCK-W": 1, "MUG-TI": 30}, "NY")
    assert events.named("stock.low") == [low("TENT-2P", 2), low("MUG-TI", 10)]


def test_failed_order_does_not_alert(store):
    with pytest.raises(OutOfStock):
        place_order(store, "c1", {"TENT-2P": 10, "LAMP-H": 9}, "NY")
    assert events.EVENTS == []
