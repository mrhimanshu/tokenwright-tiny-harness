"""Warehouse stock ledger.

Public entry point: apply_events(events) -> {"stock", "backorders", "errors"}.

Replay runs in three stages:
  1. Validate each event against its original list index. Invalid events are
     recorded in "errors" and skipped.
  2. Order the valid events by (ts, original index), so equal timestamps keep
     their list order.
  3. Replay them against the stock table, per-SKU FIFO backorder queues, and a
     global creation sequence that orders the backorder output.

The input list and its event dicts are never modified.
"""

import math
from collections import deque

RETURNS_LOCATION = "RETURNS"
EVENT_TYPES = frozenset({"receive", "ship", "return", "adjust", "transfer"})
LOC_TYPES = frozenset({"receive", "ship", "adjust"})


# ---------------------------------------------------------------------------
# Normalization and validation
# ---------------------------------------------------------------------------

def normalize_sku(raw):
    """Return the uppercase, trimmed SKU, or None if it is not a usable string."""
    if not isinstance(raw, str):
        return None
    sku = raw.strip().upper()
    return sku if sku else None


def normalize_loc(raw):
    """Return the location unchanged if it is a non-empty string, else None.

    Location codes are case-sensitive and are not trimmed.
    """
    if not isinstance(raw, str) or raw == "":
        return None
    return raw


def is_valid_qty(qty, event_type):
    """A qty must be a real int (not bool). It must be > 0, except that
    adjust events may use 0."""
    if type(qty) is not int:
        return False
    if event_type == "adjust":
        return qty >= 0
    return qty > 0


def is_valid_ts(ts):
    """A ts must be an int or float (not bool) and finite."""
    if type(ts) not in (int, float):
        return False
    return math.isfinite(ts)


def validate_event(ev):
    """Return a parsed tuple (ts, type, sku, qty, loc, dst), or None if invalid.

    For transfer events, `loc` holds src and `dst` holds dst.
    For return events, `loc` is always RETURNS_LOCATION.
    Insufficient source stock for a transfer is a replay-time error, not a
    validation error, so it is not checked here.
    """
    if not isinstance(ev, dict):
        return None

    etype = ev.get("type")
    if not isinstance(etype, str) or etype not in EVENT_TYPES:
        return None

    if "sku" not in ev or "qty" not in ev or "ts" not in ev:
        return None

    sku = normalize_sku(ev["sku"])
    if sku is None:
        return None

    qty = ev["qty"]
    if not is_valid_qty(qty, etype):
        return None

    ts = ev["ts"]
    if not is_valid_ts(ts):
        return None

    if etype in LOC_TYPES:
        loc = normalize_loc(ev.get("loc"))
        if loc is None:
            return None
        return (ts, etype, sku, qty, loc, None)

    if etype == "return":
        return (ts, etype, sku, qty, RETURNS_LOCATION, None)

    # transfer
    src = normalize_loc(ev.get("src"))
    dst = normalize_loc(ev.get("dst"))
    if src is None or dst is None:
        return None
    return (ts, etype, sku, qty, src, dst)


# ---------------------------------------------------------------------------
# Stock table helpers
# stock: dict[loc, dict[sku, qty]]; zero entries and empty locations are removed.
# ---------------------------------------------------------------------------

def add_stock(stock, loc, sku, qty):
    if qty <= 0:
        return
    skus = stock.setdefault(loc, {})
    skus[sku] = skus.get(sku, 0) + qty


def take_stock(stock, loc, sku, qty):
    """Remove qty from loc/sku. The caller must ensure enough stock exists."""
    if qty <= 0:
        return
    skus = stock[loc]
    remaining = skus[sku] - qty
    if remaining < 0:
        raise ValueError("stock would go negative")  # internal invariant
    if remaining == 0:
        del skus[sku]
        if not skus:
            del stock[loc]
    else:
        skus[sku] = remaining


def set_stock(stock, loc, sku, qty):
    """Set the count at loc/sku to exactly qty (0 removes it)."""
    current = stock.get(loc, {}).get(sku, 0)
    if qty > current:
        add_stock(stock, loc, sku, qty - current)
    elif qty < current:
        take_stock(stock, loc, sku, current - qty)


def stock_on_hand(stock, loc, sku):
    return stock.get(loc, {}).get(sku, 0)


# ---------------------------------------------------------------------------
# Backorder helpers
# Each backorder record is a mutable list [sku, qty, seq].
# queues: dict[sku, deque[record]], oldest at the left.
# ---------------------------------------------------------------------------

class _Sequence:
    """Monotonic creation counter used to order backorders globally."""

    def __init__(self):
        self.value = 0

    def next(self):
        current = self.value
        self.value += 1
        return current


def append_backorder(queues, seqgen, sku, qty):
    if qty <= 0:
        return
    queues.setdefault(sku, deque()).append([sku, qty, seqgen.next()])


def fill_backorders(queues, sku, qty):
    """Fill open backorders for sku, oldest first. Return the unused quantity."""
    remaining = qty
    queue = queues.get(sku)
    while queue and remaining > 0:
        head = queue[0]
        take = min(head[1], remaining)
        head[1] -= take
        remaining -= take
        if head[1] == 0:
            queue.popleft()
    if queue is not None and not queue:
        del queues[sku]
    return remaining


def live_backorders(queues):
    """Return all open backorder records, oldest creation first."""
    records = []
    for queue in queues.values():
        for record in queue:
            if record[1] > 0:
                records.append(record)
    records.sort(key=lambda record: record[2])
    return records


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def apply_events(events: list[dict]) -> dict:
    """Replay inventory events and return the end state.

    Returns:
        {
          "stock": {loc: {sku: qty}},          # zero entries omitted
          "backorders": [{"sku", "qty"}, ...], # oldest first
          "errors": [sorted original indexes], # rejected events
        }
    """
    errors = set()

    # Stage 1: validate, keeping original indexes.
    valid = []
    for index, ev in enumerate(events):
        parsed = validate_event(ev)
        if parsed is None:
            errors.add(index)
        else:
            valid.append((parsed[0], index, parsed))

    # Stage 2: order by timestamp, then original index for ties.
    valid.sort(key=lambda item: (item[0], item[1]))

    # Stage 3: replay.
    stock = {}
    queues = {}
    seqgen = _Sequence()

    for _ts, index, (_, etype, sku, qty, loc, dst) in valid:
        if etype == "receive":
            leftover = fill_backorders(queues, sku, qty)
            add_stock(stock, loc, sku, leftover)

        elif etype == "ship":
            have = stock_on_hand(stock, loc, sku)
            taken = min(have, qty)
            take_stock(stock, loc, sku, taken)
            shortfall = qty - taken
            append_backorder(queues, seqgen, sku, shortfall)

        elif etype == "return":
            add_stock(stock, RETURNS_LOCATION, sku, qty)

        elif etype == "adjust":
            set_stock(stock, loc, sku, qty)

        elif etype == "transfer":
            # loc holds src, dst holds dst
            if stock_on_hand(stock, loc, sku) < qty:
                errors.add(index)
                continue
            take_stock(stock, loc, sku, qty)
            add_stock(stock, dst, sku, qty)

    # Output assembly.
    out_stock = {
        loc: dict(skus)
        for loc, skus in stock.items()
        if skus
    }
    out_backorders = [
        {"sku": record[0], "qty": record[1]}
        for record in live_backorders(queues)
    ]
    return {
        "stock": out_stock,
        "backorders": out_backorders,
        "errors": sorted(errors),
    }
