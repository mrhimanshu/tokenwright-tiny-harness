"""Warehouse stock ledger.

Public API: apply_events(events) -> dict

Returns {"stock": {loc: {sku: qty}}, "backorders": [{"sku", "qty"}, ...],
"errors": [sorted original indexes]}.
"""
from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass
from typing import Any

__all__ = ["apply_events"]

_TYPES = frozenset({"receive", "ship", "return", "adjust", "transfer"})
_RETURNS_LOC = "RETURNS"


@dataclass(frozen=True, slots=True)
class _Event:
    index: int
    type: str
    sku: str
    qty: int
    ts: int | float
    loc: str | None = None
    src: str | None = None
    dst: str | None = None


class _Backorder:
    __slots__ = ("seq", "qty")

    def __init__(self, seq: int, qty: int) -> None:
        self.seq = seq
        self.qty = qty


def _is_name(value: Any) -> bool:
    return isinstance(value, str) and len(value) > 0


def _validate(index: int, raw: Any) -> _Event | None:
    """Return a normalized event, or None if the event must be rejected."""
    if not isinstance(raw, dict):
        return None

    etype = raw.get("type")
    if not isinstance(etype, str) or etype not in _TYPES:
        return None

    ts = raw.get("ts")
    if isinstance(ts, bool) or not isinstance(ts, (int, float)):
        return None
    if isinstance(ts, float) and not math.isfinite(ts):
        return None

    sku_raw = raw.get("sku")
    if not isinstance(sku_raw, str):
        return None
    sku = sku_raw.strip().upper()
    if not sku:
        return None

    qty = raw.get("qty")
    if isinstance(qty, bool) or not isinstance(qty, int):
        return None
    if etype == "adjust":
        if qty < 0:
            return None
    elif qty <= 0:
        return None

    loc = src = dst = None
    if etype in ("receive", "ship", "adjust"):
        loc = raw.get("loc")
        if not _is_name(loc):
            return None
    elif etype == "transfer":
        src = raw.get("src")
        dst = raw.get("dst")
        if not _is_name(src) or not _is_name(dst):
            return None
    # "return" ignores any loc value entirely.

    return _Event(index, etype, sku, qty, ts, loc, src, dst)


class _Ledger:
    def __init__(self) -> None:
        self.stock: dict[str, dict[str, int]] = {}
        self.backorders: dict[str, deque[_Backorder]] = {}
        self.errors: set[int] = set()
        self._next_seq = 0

    # --- stock helpers (invariant: every stored count is > 0) ---

    def _available(self, loc: str, sku: str) -> int:
        return self.stock.get(loc, {}).get(sku, 0)

    def _add_stock(self, loc: str, sku: str, qty: int) -> None:
        skus = self.stock.setdefault(loc, {})
        skus[sku] = skus.get(sku, 0) + qty

    def _remove_stock(self, loc: str, sku: str, qty: int) -> None:
        """Remove qty; caller guarantees qty <= available."""
        skus = self.stock[loc]
        left = skus[sku] - qty
        if left:
            skus[sku] = left
        else:
            del skus[sku]
        if not skus:
            del self.stock[loc]

    # --- operations ---

    def receive(self, sku: str, qty: int, loc: str) -> None:
        remaining = qty
        queue = self.backorders.get(sku)
        while queue and remaining:
            head = queue[0]
            if head.qty <= remaining:
                remaining -= head.qty
                queue.popleft()
            else:
                head.qty -= remaining
                remaining = 0
        if sku in self.backorders and not self.backorders[sku]:
            del self.backorders[sku]
        if remaining:
            self._add_stock(loc, sku, remaining)

    def ship(self, sku: str, qty: int, loc: str) -> None:
        shipped = min(self._available(loc, sku), qty)
        if shipped:
            self._remove_stock(loc, sku, shipped)
        short = qty - shipped
        if short:
            queue = self.backorders.setdefault(sku, deque())
            queue.append(_Backorder(self._next_seq, short))
            self._next_seq += 1

    def return_stock(self, sku: str, qty: int) -> None:
        self._add_stock(_RETURNS_LOC, sku, qty)

    def adjust(self, sku: str, qty: int, loc: str) -> None:
        if qty == 0:
            have = self._available(loc, sku)
            if have:
                self._remove_stock(loc, sku, have)
        else:
            self.stock.setdefault(loc, {})[sku] = qty

    def transfer(self, index: int, sku: str, qty: int, src: str, dst: str) -> None:
        if self._available(src, sku) < qty:
            self.errors.add(index)
            return
        self._remove_stock(src, sku, qty)
        self._add_stock(dst, sku, qty)

    def apply(self, ev: _Event) -> None:
        if ev.type == "receive":
            self.receive(ev.sku, ev.qty, ev.loc)  # type: ignore[arg-type]
        elif ev.type == "ship":
            self.ship(ev.sku, ev.qty, ev.loc)  # type: ignore[arg-type]
        elif ev.type == "return":
            self.return_stock(ev.sku, ev.qty)
        elif ev.type == "adjust":
            self.adjust(ev.sku, ev.qty, ev.loc)  # type: ignore[arg-type]
        elif ev.type == "transfer":
            self.transfer(ev.index, ev.sku, ev.qty, ev.src, ev.dst)  # type: ignore[arg-type]


def _materialize(ledger: _Ledger) -> dict[str, Any]:
    stock = {loc: dict(skus) for loc, skus in ledger.stock.items() if skus}

    open_backorders: list[tuple[int, str, int]] = []
    for sku, queue in ledger.backorders.items():
        for bo in queue:
            open_backorders.append((bo.seq, sku, bo.qty))
    open_backorders.sort(key=lambda t: t[0])

    return {
        "stock": stock,
        "backorders": [{"sku": sku, "qty": qty} for _, sku, qty in open_backorders],
        "errors": sorted(ledger.errors),
    }


def apply_events(events: list[dict]) -> dict:
    """Replay warehouse stock events and return the end state.

    Events are validated first (rejected indexes go to "errors"), then the
    valid ones are applied in (ts, original index) order. The input list and
    its dicts are never modified.
    """
    if not isinstance(events, list):
        raise TypeError("events must be a list")

    ledger = _Ledger()
    valid: list[_Event] = []
    for index, raw in enumerate(events):
        ev = _validate(index, raw)
        if ev is None:
            ledger.errors.add(index)
        else:
            valid.append(ev)

    valid.sort(key=lambda e: (e.ts, e.index))
    for ev in valid:
        ledger.apply(ev)

    return _materialize(ledger)
