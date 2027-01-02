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


def test_partial_then_rest(store):
    o = place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "NY")
    first = refund(store, o.id, {"MUG-TI": 1})
    assert first == Money(2495 + 221)  # 24.95 * 8.875% = 2.214
    assert o.status == "partially_refunded"
    assert store.get_product("MUG-TI").stock == 39
    assert first + refund(store, o.id) == o.total
    assert o.status == "refunded"
    assert store.get_product("MUG-TI").stock == 40


def test_tax_rounds_half_up(store):
    store.get_product("LAMP-H").price = Money(200)
    o = place_order(store, "c1", {"LAMP-H": 2}, "TX")
    assert refund(store, o.id, {"LAMP-H": 1}) == Money(213)  # tax 12.5 cents


@pytest.mark.parametrize("region", ["NY", "CA", "TX", "OR"])
def test_one_at_a_time_adds_up_to_total(store, region):
    o = place_order(store, "c1", {"LAMP-H": 7, "SOCK-W": 3}, region)
    paid = Money.zero()
    for sku, n in (("LAMP-H", 7), ("SOCK-W", 3)):
        for _ in range(n):
            paid += refund(store, o.id, {sku: 1})
    assert paid == o.total
    assert o.status == "refunded"


@pytest.mark.parametrize("items", [
    {"SOCK-W": 1}, {"MUG-TI": 2}, {"MUG-TI": 0}, {"MUG-TI": -1}, {"MUG-TI": 1.0}, {},
    {"MUG-TI": 1, "SOCK-W": 1},
])
def test_bad_refund_changes_nothing(store, items):
    o = place_order(store, "c1", {"MUG-TI": 2}, "NY")
    refund(store, o.id, {"MUG-TI": 1})
    events.clear()
    with pytest.raises(ValidationError):
        refund(store, o.id, items)
    assert store.get_product("MUG-TI").stock == 39
    assert o.status == "partially_refunded"
    assert events.EVENTS == []


def test_unknown_order(store):
    with pytest.raises(NotFound):
        refund(store, "NOPE")
