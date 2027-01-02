import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock


def low_skus():
    return [e["sku"] for e in events.named("stock.low")]


def test_not_emitted_above_level(store):
    place_order(store, "c1", {"TENT-2P": 8}, "NY")  # 12 -> 4, level 3
    assert low_skus() == []


@pytest.mark.parametrize("qty, left", [(9, 3), (10, 2), (12, 0)])
def test_emitted_at_or_below_level(store, qty, left):
    place_order(store, "c1", {"TENT-2P": qty}, "NY")
    assert events.named("stock.low") == [
        {"name": "stock.low", "sku": "TENT-2P", "stock": left, "reorder_level": 3}
    ]


def test_fires_once_until_restocked_above_level(store):
    place_order(store, "c1", {"TENT-2P": 9}, "NY")  # 3 left
    place_order(store, "c1", {"TENT-2P": 1}, "NY")  # 2 left
    store.restock("TENT-2P", 1)  # back to 3, still low
    place_order(store, "c1", {"TENT-2P": 1}, "NY")
    assert low_skus() == ["TENT-2P"]
    store.restock("TENT-2P", 5)  # 7
    place_order(store, "c1", {"TENT-2P": 4}, "NY")
    assert low_skus() == ["TENT-2P", "TENT-2P"]


def test_level_zero_is_untracked(store):
    place_order(store, "c1", {"LAMP-H": 8}, "NY")
    assert store.get_product("LAMP-H").stock == 0
    assert low_skus() == []


def test_one_event_per_newly_low_product(store):
    place_order(store, "c1", {"TENT-2P": 9, "SOCK-W": 1, "MUG-TI": 30}, "NY")
    assert low_skus() == ["TENT-2P", "MUG-TI"]


def test_failed_checkout_emits_nothing(store):
    with pytest.raises(OutOfStock):
        place_order(store, "c1", {"TENT-2P": 9, "LAMP-H": 9}, "NY")
    assert low_skus() == []
