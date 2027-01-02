import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock


def buy(store, **cart):
    place_order(store, "c1", {k.replace("_", "-"): v for k, v in cart.items()}, "TX")


def low():
    return [(e["sku"], e["stock"]) for e in events.named("stock.low")]


@pytest.mark.parametrize("qty, left", [(9, 3), (11, 1), (12, 0)])
def test_alerts_when_reaching_or_passing_level(store, qty, left):
    buy(store, TENT_2P=qty)
    assert low() == [("TENT-2P", left)]


def test_no_alert_above_level(store):
    buy(store, TENT_2P=8)
    assert low() == []


def test_no_repeat_until_restocked_above_level(store):
    buy(store, TENT_2P=9)
    buy(store, TENT_2P=1)
    store.restock("TENT-2P", 1)  # back to 3: still not above the level
    buy(store, TENT_2P=1)
    assert low() == [("TENT-2P", 3)]
    store.restock("TENT-2P", 5)  # 7
    buy(store, TENT_2P=4)
    assert low() == [("TENT-2P", 3), ("TENT-2P", 3)]


def test_untracked_product_never_alerts(store):
    buy(store, LAMP_H=8)
    assert low() == []


def test_alerts_each_crossing_product(store):
    buy(store, TENT_2P=9, MUG_TI=30, SOCK_W=1)
    assert low() == [("TENT-2P", 3), ("MUG-TI", 10)]


def test_failed_order_does_not_alert(store):
    with pytest.raises(OutOfStock):
        buy(store, TENT_2P=9, LAMP_H=9)
    assert low() == []
