import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock


def buy(store, **cart):
    place_order(store, "c1", {sku.replace("_", "-"): qty for sku, qty in cart.items()}, "OR")


def low():
    return [(e["sku"], e["stock"]) for e in events.named("stock.low")]


def test_silent_above_level(store):
    buy(store, TENT_2P=8)  # 4 left, level 3
    assert low() == []


@pytest.mark.parametrize("qty, left", [(9, 3), (11, 1), (12, 0)])
def test_alerts_when_crossing_to_or_below_level(store, qty, left):
    buy(store, TENT_2P=qty)
    assert low() == [("TENT-2P", left)]


def test_alerts_once_while_low(store):
    buy(store, TENT_2P=9)
    buy(store, TENT_2P=1)
    assert low() == [("TENT-2P", 3)]


def test_rearms_only_after_restock_above_level(store):
    buy(store, TENT_2P=10)  # 2 left
    store.restock("TENT-2P", 1)  # 3: still low
    buy(store, TENT_2P=1)
    assert low() == [("TENT-2P", 2)]
    store.restock("TENT-2P", 5)  # 7
    buy(store, TENT_2P=4)
    assert low() == [("TENT-2P", 2), ("TENT-2P", 3)]


def test_level_zero_never_alerts(store):
    buy(store, LAMP_H=8)
    assert low() == []


def test_one_event_per_product_that_crossed(store):
    buy(store, TENT_2P=9, MUG_TI=30, SOCK_W=1)
    assert low() == [("TENT-2P", 3), ("MUG-TI", 10)]


def test_failed_checkout_emits_nothing(store):
    with pytest.raises(OutOfStock):
        buy(store, TENT_2P=9, LAMP_H=9)
    assert low() == []
