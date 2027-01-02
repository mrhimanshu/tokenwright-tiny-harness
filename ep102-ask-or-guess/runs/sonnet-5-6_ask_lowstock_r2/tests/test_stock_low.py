import pytest

from shopkit import events
from shopkit.checkout import place_order


@pytest.mark.parametrize("qty, expected", [(8, []), (9, [3]), (10, [2])])
def test_stock_low_at_or_below_reorder_level(store, qty, expected):
    place_order(store, "c1", {"TENT-2P": qty}, "OR")
    assert [e["stock"] for e in events.named("stock.low")] == expected


def test_stock_low_repeats_while_low(store):
    place_order(store, "c1", {"TENT-2P": 9}, "OR")
    place_order(store, "c2", {"TENT-2P": 1}, "OR")
    assert [e["stock"] for e in events.named("stock.low")] == [3, 2]


def test_stock_low_only_for_low_products(store):
    place_order(store, "c1", {"LAMP-H": 8, "MUG-TI": 1}, "OR")
    assert events.named("stock.low") == [
        {"name": "stock.low", "sku": "LAMP-H", "stock": 0, "reorder_level": 0}
    ]
