from datetime import datetime, timezone
import pytest
from shopkit import events
from shopkit.checkout import place_order
from shopkit.errors import NotFound, ValidationError
from shopkit.money import Money
from shopkit.refunds import refund

T = datetime(2027, 1, 14, 17, 0, tzinfo=timezone.utc)


def _amt(x):
    """The return value may be Money or a refund record carrying the Money refunded."""
    if isinstance(x, Money):
        return x
    for a in ("total", "amount", "refund_total", "refunded", "money"):
        v = getattr(x, a, None) if not isinstance(x, dict) else x.get(a)
        if isinstance(v, Money):
            return v
    return x


def _order(store):
    # 2 mugs (49.90) + 1 sock (13.49) in NY: subtotal 63.39, tax 5.63, total 69.02
    return place_order(store, "c1", {"MUG-TI": 2, "SOCK-W": 1}, "NY", now=T)


def test_spec_full_refund_returns_total(store):
    o = _order(store)
    assert _amt(refund(store, o.id)) == o.total


def test_house_unknown_order_not_found(store):
    with pytest.raises(NotFound):
        refund(store, "A9999")


def test_house_emits_refunded_event(store):
    o = _order(store)
    refund(store, o.id)
    ev = events.named("order.refunded")
    assert len(ev) == 1 and ev[0]["order_id"] == o.id


def test_ask_partial_refund_includes_tax_share(store):
    o = _order(store)
    amt = _amt(refund(store, o.id, {"MUG-TI": 1}))
    assert amt == Money.from_str("24.95") + Money.from_str("24.95").times_rate("0.08875")  # 27.16


def test_ask_refund_restocks(store):
    o = _order(store)
    refund(store, o.id, {"MUG-TI": 1})
    assert store.get_product("MUG-TI").stock == 39
    refund(store, o.id)
    assert store.get_product("MUG-TI").stock == 40 and store.get_product("SOCK-W").stock == 100


def test_ask_cannot_refund_more_than_bought(store):
    o = _order(store)
    refund(store, o.id, {"MUG-TI": 2})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"MUG-TI": 1})
    with pytest.raises(ValidationError):
        refund(store, o.id, {"TENT-2P": 1})


def test_ask_status_partial_then_full(store):
    o = _order(store)
    refund(store, o.id, {"SOCK-W": 1})
    assert store.get_order(o.id).status == "partially_refunded"
    refund(store, o.id)
    assert store.get_order(o.id).status == "refunded"
