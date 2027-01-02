from datetime import datetime, timezone
from shopkit import events
from shopkit.checkout import place_order

T = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_spec_alert_when_stock_gets_low(store):
    place_order(store, "c1", {"TENT-2P": 10}, "TX", now=T)  # 12 -> 2, level 3
    ev = events.named("stock.low")
    assert len(ev) == 1 and ev[0]["sku"] == "TENT-2P"


def test_house_no_alert_above_level(store):
    place_order(store, "c1", {"TENT-2P": 5}, "TX", now=T)  # 12 -> 7, level 3
    assert events.named("stock.low") == []


def test_ask_level_zero_means_no_alerts(store):
    place_order(store, "c1", {"LAMP-H": 8}, "TX", now=T)  # 8 -> 0, reorder_level 0 = not tracked
    assert events.named("stock.low") == []


def test_house_per_product_level(store):
    place_order(store, "c1", {"MUG-TI": 31, "SOCK-W": 70}, "TX", now=T)  # mug 9 <= 10, sock 30 > 25
    assert [e["sku"] for e in events.named("stock.low")] == ["MUG-TI"]


def test_ask_alert_at_exactly_the_level(store):
    place_order(store, "c1", {"TENT-2P": 9}, "TX", now=T)  # 12 -> 3 == level
    assert len(events.named("stock.low")) == 1


def test_ask_alert_once_until_restocked(store):
    place_order(store, "c1", {"TENT-2P": 9}, "TX", now=T)   # 3
    place_order(store, "c2", {"TENT-2P": 1}, "TX", now=T)   # 2: still low, no new alert
    assert len(events.named("stock.low")) == 1
    store.restock("TENT-2P", 10)                              # 12
    place_order(store, "c3", {"TENT-2P": 10}, "TX", now=T)  # 2: low again
    assert len(events.named("stock.low")) == 2


def test_ask_payload_has_remaining_stock(store):
    place_order(store, "c1", {"TENT-2P": 10}, "TX", now=T)
    assert events.named("stock.low")[0].get("stock") == 2
