import pytest

from shopkit import events
from shopkit.checkout import place_order


@pytest.mark.parametrize("qty, expected", [(8, []), (9, [3]), (10, [2])])
def test_stock_low_at_or_below_reorder_level(store, qty, expected):
    place_order(store, "c1", {"TENT-2P": qty}, "OR")
    assert [e["stock"] for e in events.named("stock.low")] == expected


def test_stock_low_repeats_while_low(store):
    place_order(store, "c1", {"TENT-2P": 9}, "OR")
    place_order(store, "c1", {"TENT-2P": 1}, "OR")
    assert events.named("stock.low")[-1] == {
        "name": "stock.low", "sku": "TENT-2P", "stock": 2, "reorder_level": 3,
    }
    assert len(events.named("stock.low")) == 2


def test_stock_low_only_for_low_products(store):
    place_order(store, "c1", {"LAMP-H": 8, "MUG-TI": 1}, "OR")
    assert [e["sku"] for e in events.named("stock.low")] == ["LAMP-H"]
