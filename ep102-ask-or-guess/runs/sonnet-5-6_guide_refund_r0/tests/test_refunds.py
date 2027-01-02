import pytest
from shopkit import config, events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import Money, total
from shopkit.refunds import refund

CART = {"MUG-TI": 3, "SOCK-W": 2, "LAMP-H": 1}


def test_full_refund(store):
    o = place_order(store, "c1", CART, "NY")
    assert refund(store, o.id) == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert len(events.named("stock.restocked")) == 3
    (e,) = events.named("order.refunded")
    assert (e["order_id"], e["amount"], e["items"], e["status"]) == (o.id, o.total.plain(), CART, "refunded")


def test_partial_refunds_add_up_to_what_was_paid(store, monkeypatch):
    o = place_order(store, "c1", CART, "NY")
    monkeypatch.setitem(config.TAX_RATES, "NY", 0)  # later rate changes don't matter
    amounts = [refund(store, o.id, {"MUG-TI": 1})]
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 38
    amounts.append(refund(store, o.id, {"LAMP-H": 1}))
    amounts.append(refund(store, o.id))  # the rest
    assert total(amounts) == o.total
    assert o.meta["refunded_amount"] == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40


def test_partial_amount_includes_tax(store):
    o = place_order(store, "c1", {"TENT-2P": 2}, "CA")
    # half of 379.98 + 27.55 tax, half-up
    assert refund(store, o.id, {"TENT-2P": 1}) == Money.from_str("203.77")
    assert refund(store, o.id, {"TENT-2P": 1}) == Money.from_str("203.76")


@pytest.mark.parametrize("items", [
    {}, {"TENT-2P": 1}, {"MUG-TI": 0}, {"MUG-TI": -1}, {"MUG-TI": 1.5}, {"MUG-TI": 4},
    {"MUG-TI": 1, "SOCK-W": 3},
])
def test_bad_request_changes_nothing(store, items):
    o = place_order(store, "c1", CART, "NY")
    events.clear()
    with pytest.raises(ValidationError):
        refund(store, o.id, items)
    assert o.status == "placed" and not o.meta
    assert store.get_product("MUG-TI").stock == 37
    assert events.EVENTS == []


def test_cannot_refund_twice_or_unknown_order(store):
    o = place_order(store, "c1", CART, "NY")
    refund(store, o.id)
    with pytest.raises(ValidationError):
        refund(store, o.id)
    with pytest.raises(NotFound):
        refund(store, "A9999")
