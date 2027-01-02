from datetime import datetime, timezone

import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import ValidationError
from shopkit.models import LineItem
from shopkit.money import Money
from shopkit.pricing import compute_totals
from shopkit.refunds import refund

NOON = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def test_full_refund_returns_total_incl_tax_and_restocks(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 3}, "NY", now=NOON)
    events.clear()
    o = refund(store, o.id)
    assert o.status == "refunded"
    assert o.meta["refunded_cents"] == o.total.cents
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100
    ev = events.named("order.refunded")
    assert len(ev) == 1 and ev[0]["amount"] == o.total.plain() and ev[0]["status"] == "refunded"
    assert len(events.named("stock.restocked")) == 2


def test_partial_refund_amount_includes_tax(store):
    o = place_order(store, "c1", {"TENT-2P": 2}, "NY", now=NOON)
    events.clear()
    o = refund(store, o.id, {"TENT-2P": 1})
    net = Money.from_str("189.99")
    _, _, expected_total = compute_totals([LineItem("TENT-2P", 1, net)], "NY")
    assert events.named("order.refunded")[0]["amount"] == expected_total.plain()
    assert expected_total > net  # tax included
    assert o.status == "partially_refunded"
    assert store.get_product("TENT-2P").stock == 11


def test_partial_then_rest_sums_exactly_to_total(store):
    o = place_order(store, "c1", {"MUG-TI": 3, "SOCK-W": 1}, "CA", now=NOON)
    refund(store, o.id, {"MUG-TI": 1})
    refund(store, o.id, {"MUG-TI": 1, "SOCK-W": 1})
    o = refund(store, o.id)  # the rest
    assert o.status == "refunded"
    total_refunded = sum(Money.from_str(e["amount"]).cents for e in events.named("order.refunded"))
    assert total_refunded == o.total.cents


def test_cannot_over_refund(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "OR", now=NOON)
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 3})
    refund(store, o.id, {"MUG-TI": 2})
    with pytest.raises(ValidationError):
        refund(store, o.id)


def test_bad_input_changes_nothing(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "OR", now=NOON)
    events.clear()
    for bad in [{"LAMP-H": 1}, {"MUG-TI": 0}, {"MUG-TI": 1.5}, {}, "MUG-TI"]:
        with pytest.raises(ValidationError):
            refund(store, o.id, bad)
    assert o.status == "placed" and store.get_product("MUG-TI").stock == 38
    assert events.named("order.refunded") == [] and events.named("stock.restocked") == []
