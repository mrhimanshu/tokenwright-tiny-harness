import pytest

from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import OutOfStock


def test_above_reorder_level_is_quiet(store):
    place_order(store, "c1", {"TENT-2P": 8}, "OR")  # 12 -> 4, level 3
    assert events.named("stock.low") == []


def test_reaching_reorder_level_emits(store):
    place_order(store, "c1", {"TENT-2P": 9, "MUG-TI": 1}, "OR")  # tent 12 -> 3
    assert events.named("stock.low") == [
        {"name": "stock.low", "sku": "TENT-2P", "stock": 3, "reorder_level": 3}
    ]


def test_emits_again_while_still_low(store):
    place_order(store, "c1", {"TENT-2P": 10}, "OR")
    place_order(store, "c2", {"TENT-2P": 1}, "OR")
    assert [e["stock"] for e in events.named("stock.low")] == [2, 1]


def test_selling_out_with_zero_level_emits(store):
    place_order(store, "c1", {"LAMP-H": 8}, "OR")
    assert events.named("stock.low")[0]["stock"] == 0


def test_failed_checkout_is_quiet(store):
    with pytest.raises(OutOfStock):
        place_order(store, "c1", {"TENT-2P": 10, "LAMP-H": 9}, "OR")
    assert events.named("stock.low") == []
