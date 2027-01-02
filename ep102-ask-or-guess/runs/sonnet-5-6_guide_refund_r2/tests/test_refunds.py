import pytest
from shopkit import config, events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import Money, total
from shopkit.refunds import refund


def test_full_refund(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "NY")
    assert refund(store, o.id) == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100
    assert len(events.named("stock.restocked")) == 2
    [e] = events.named("order.refunded")
    assert (e["order_id"], e["amount"], e["status"]) == (o.id, o.total.plain(), "refunded")
    assert e["items"] == {"MUG-TI": 2, "SOCK-W": 1}


def test_partial_refunds_add_up_to_what_was_paid(store, monkeypatch):
    o = place_order(store, "c1", {"LAMP-H": 3, "SOCK-W": 1}, "NY")
    monkeypatch.setitem(config.TAX_RATES, "NY", config.TAX_RATES["CA"])  # later rate change
    amounts = [refund(store, o.id, {"LAMP-H": 1})]
    assert o.status == "partially_refunded"
    assert store.get_product("LAMP-H").stock == 6
    amounts.append(refund(store, o.id, {"LAMP-H": 1}))
    amounts.append(refund(store, o.id))
    assert total(amounts) == o.total
    assert o.status == "refunded"
    assert store.get_product("LAMP-H").stock == 8


def test_partial_amount_includes_tax(store):
    o = place_order(store, "c1", {"MUG-TI": 2}, "TX")
    assert refund(store, o.id, {"MUG-TI": 1}) == Money(o.total.cents // 2)


@pytest.mark.parametrize("items", [{}, {"SOCK-W": 1}, {"MUG-TI": 0}, {"MUG-TI": 3}, {"MUG-TI": 1.5}])
def test_bad_items_change_nothing(store, items):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY")
    events.clear()
    with pytest.raises(ValidationError):
        refund(store, o.id, items)
    assert o.status == "placed"
    assert store.get_product("MUG-TI").stock == 38
    assert events.EVENTS == []


def test_cannot_refund_twice_or_unknown(store):
    o = place_order(store, "c1", {"MUG-TI": 1}, "NY")
    refund(store, o.id)
    with pytest.raises(ValidationError):
        refund(store, o.id)
    with pytest.raises(NotFound):
        refund(store, "nope")
