import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock


def test_no_event_above_reorder_level(store):
    place_order(store, "c1", {"TENT-2P": 8}, "OR")  # 4 left, level 3
    assert events.named("stock.low") == []


@pytest.mark.parametrize("qty, left", [(9, 3), (10, 2)])
def test_event_at_or_below_reorder_level(store, qty, left):
    place_order(store, "c1", {"TENT-2P": qty, "MUG-TI": 1}, "OR")
    assert events.named("stock.low") == [
        {"name": "stock.low", "sku": "TENT-2P", "stock": left, "reorder_level": 3}
    ]


def test_repeats_while_still_low(store):
    place_order(store, "c1", {"TENT-2P": 9}, "OR")
    place_order(store, "c2", {"TENT-2P": 1}, "OR")
    assert [e["stock"] for e in events.named("stock.low")] == [3, 2]


def test_no_event_when_order_fails(store):
    with pytest.raises(OutOfStock):
        place_order(store, "c1", {"TENT-2P": 10, "LAMP-H": 9}, "OR")
    assert events.named("stock.low") == []
