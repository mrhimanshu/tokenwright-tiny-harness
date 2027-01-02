from datetime import datetime, timezone

from shopkit import events
from shopkit.checkout import place_order
from shopkit.models import Product
from shopkit.money import Money

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def low(sku=None):
    return [e for e in events.named("stock.low") if sku is None or e["sku"] == sku]


def test_alerts_when_crossing_level(store):
    # MUG-TI: stock 40, reorder_level 10. Buy 31 -> 9 left (crosses).
    place_order(store, "c1", {"MUG-TI": 31}, "TX", now=NOON)
    assert low("MUG-TI") == [{"name": "stock.low", "sku": "MUG-TI", "stock": 9}]


def test_exactly_at_level_alerts(store):
    # TENT-2P: stock 12, reorder_level 3. Buy 9 -> 3 left (<= level).
    place_order(store, "c1", {"TENT-2P": 9}, "TX", now=NOON)
    assert low("TENT-2P") == [{"name": "stock.low", "sku": "TENT-2P", "stock": 3}]


def test_no_alert_above_level(store):
    place_order(store, "c1", {"MUG-TI": 5}, "TX", now=NOON)
    assert low() == []


def test_no_repeat_while_stays_low(store):
    place_order(store, "c1", {"TENT-2P": 9}, "TX", now=NOON)  # 12 -> 3, alert
    place_order(store, "c1", {"TENT-2P": 1}, "TX", now=NOON)  # 3 -> 2, no repeat
    assert [e["stock"] for e in low("TENT-2P")] == [3]


def test_alerts_again_after_restock(store):
    place_order(store, "c1", {"TENT-2P": 9}, "TX", now=NOON)  # alert at 3
    store.restock("TENT-2P", 10)                              # 3 -> 13
    place_order(store, "c1", {"TENT-2P": 11}, "TX", now=NOON) # 13 -> 2, alert
    assert [e["stock"] for e in low("TENT-2P")] == [3, 2]


def test_reorder_level_zero_never_alerts(store):
    place_order(store, "c1", {"LAMP-H": 8}, "TX", now=NOON)   # 8 -> 0
    assert low() == []


def test_no_alert_when_order_fails(store):
    try:
        place_order(store, "c1", {"TENT-2P": 99}, "TX", now=NOON)
    except Exception:
        pass
    assert low() == []
