import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import Money
from shopkit.refunds import refund


def test_full_refund(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "NY")
    assert refund(store, o.id) == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40
    assert store.get_product("SOCK-W").stock == 100
    assert [e["order_id"] for e in events.named("order.refunded")] == [o.id]
    assert len(events.named("stock.restocked")) == 2
    with pytest.raises(ValidationError):
        refund(store, o.id)


def test_partial_refund_uses_price_paid_and_rounds_tax_half_up(store):
    store.get_product("MUG-TI").price = Money(200)
    o = place_order(store, "c1", {"MUG-TI": 3}, "TX")
    store.get_product("MUG-TI").price = Money(999)
    # 200 * 0.0625 = 12.5 -> 13
    assert refund(store, o.id, {"MUG-TI": 1}) == Money(213)
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 38


def test_rest_after_partial(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "CA")
    first = refund(store, o.id, {"MUG-TI": 1})
    assert first + refund(store, o.id) == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40


@pytest.mark.parametrize("region", ["NY", "CA", "TX", "OR"])
@pytest.mark.parametrize("cents", [1, 8, 399])
def test_unit_by_unit_adds_up_to_total(store, region, cents):
    store.get_product("SOCK-W").price = Money(cents)
    o = place_order(store, "c1", {"SOCK-W": 20}, region)
    paid = Money.zero()
    for _ in range(20):
        amount = refund(store, o.id, {"SOCK-W": 1})
        assert amount >= Money.zero()
        paid += amount
    assert paid == o.total
    assert o.status == "refunded"


@pytest.mark.parametrize("items", [
    {}, {"LAMP-H": 1}, {"SOCK-W": 1, "MUG-TI": 2}, {"MUG-TI": 0}, {"MUG-TI": -1}, {"MUG-TI": 0.5},
])
def test_bad_request_changes_nothing(store, items):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "NY")
    refund(store, o.id, {"MUG-TI": 1})
    events.clear()
    with pytest.raises(ValidationError):
        refund(store, o.id, items)
    assert store.get_product("MUG-TI").stock == 39
    assert store.get_product("SOCK-W").stock == 99
    assert o.status == "partially_refunded"
    assert events.EVENTS == []


def test_unknown_order(store):
    with pytest.raises(NotFound):
        refund(store, "A9999")
