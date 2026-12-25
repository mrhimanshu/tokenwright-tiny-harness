"""Warehouse stock ledger.

apply_events(events) validates a batch of stock events, applies the valid
ones in timestamp order (ties keep list order), and returns the resulting
stock by location, the open backorder queue (oldest first), and the sorted
original indexes of rejected events.

The function is pure: it performs no I/O, uses no global state, never
mutates its input, never raises on malformed event content, and always
returns the same output for the same input.
"""

import math

_TYPES = ("receive", "ship", "return", "adjust", "transfer")
RETURNS_LOC = "RETURNS"


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------

def _normalize_sku(raw):
    """Return the uppercase, trimmed SKU, or None if invalid."""
    if not isinstance(raw, str):
        return None
    sku = raw.strip().upper()
    return sku or None


def _valid_qty(value, allow_zero):
    """Quantities must be non-bool ints > 0; zero only when allow_zero."""
    if isinstance(value, bool) or not isinstance(value, int):
        return False
    if value > 0:
        return True
    return allow_zero and value == 0


def _valid_ts(value):
    """Timestamps must be non-bool int or finite float."""
    if isinstance(value, bool):
        return False
    if isinstance(value, int):
        # Python ints are exact; math.isfinite would overflow on huge ints.
        return True
    if isinstance(value, float):
        return math.isfinite(value)
    return False


def _valid_loc(value):
    """Locations are used exactly as given; they must be non-empty strings."""
    return isinstance(value, str) and len(value) > 0


def _validate(event):
    """Return a normalized copy of a valid event, or None if it is invalid.

    The input event is only read, never written.
    """
    if not isinstance(event, dict):
        return None

    etype = event.get("type")
    if not isinstance(etype, str) or etype not in _TYPES:
        return None

    sku = _normalize_sku(event.get("sku"))
    if sku is None:
        return None

    ts = event.get("ts")
    if not _valid_ts(ts):
        return None

    qty = event.get("qty")
    if not _valid_qty(qty, allow_zero=(etype == "adjust")):
        return None

    norm = {"type": etype, "sku": sku, "ts": ts, "qty": qty}

    if etype == "transfer":
        src = event.get("src")
        dst = event.get("dst")
        if not (_valid_loc(src) and _valid_loc(dst)):
            return None
        norm["src"] = src
        norm["dst"] = dst
    elif etype == "return":
        # loc is ignored for returns; RETURNS is always used.
        pass
    else:
        loc = event.get("loc")
        if not _valid_loc(loc):
            return None
        norm["loc"] = loc

    return norm


# ---------------------------------------------------------------------------
# Ledger state and operations
# ---------------------------------------------------------------------------

class _Ledger:
    """Mutable internal state for one apply_events call.

    stock:       {loc: {sku: qty}} with every qty > 0 and no empty locations.
    backorders:  list of {"sku": str, "qty": int} with qty > 0, oldest first.
    """

    def __init__(self):
        self.stock = {}
        self.backorders = []

    def _on_hand(self, loc, sku):
        return self.stock.get(loc, {}).get(sku, 0)

    def _add(self, loc, sku, qty):
        if qty <= 0:
            return
        by_sku = self.stock.setdefault(loc, {})
        by_sku[sku] = by_sku.get(sku, 0) + qty

    def _remove(self, loc, sku, qty):
        """Remove qty; caller guarantees qty <= on-hand quantity."""
        by_sku = self.stock[loc]
        left = by_sku[sku] - qty
        if left > 0:
            by_sku[sku] = left
        else:
            del by_sku[sku]
        if not by_sku:
            del self.stock[loc]

    def receive(self, sku, qty, loc):
        """Fill same-SKU backorders oldest first; add the rest to loc."""
        remaining = qty
        kept = []
        for bo in self.backorders:
            if remaining > 0 and bo["sku"] == sku:
                if bo["qty"] <= remaining:
                    remaining -= bo["qty"]  # fully filled: drop it
                else:
                    kept.append({"sku": sku, "qty": bo["qty"] - remaining})
                    remaining = 0
            else:
                kept.append(bo)
        self.backorders = kept
        self._add(loc, sku, remaining)

    def ship(self, sku, qty, loc):
        """Ship up to qty from loc; append any shortfall as a backorder."""
        taken = min(self._on_hand(loc, sku), qty)
        if taken > 0:
            self._remove(loc, sku, taken)
        short = qty - taken
        if short > 0:
            self.backorders.append({"sku": sku, "qty": short})

    def return_stock(self, sku, qty):
        """Returned stock goes to RETURNS and never fills backorders."""
        self._add(RETURNS_LOC, sku, qty)

    def adjust(self, sku, qty, loc):
        """Set the count at loc to exactly qty. Never touches backorders."""
        if qty == 0:
            by_sku = self.stock.get(loc)
            if by_sku is not None:
                by_sku.pop(sku, None)
                if not by_sku:
                    del self.stock[loc]
        else:
            self.stock.setdefault(loc, {})[sku] = qty

    def transfer(self, sku, qty, src, dst):
        """Move qty from src to dst. Returns False (no change) if src is short.

        Never touches backorders. src == dst works: remove then add nets to
        no change, provided the source had enough stock.
        """
        if self._on_hand(src, sku) < qty:
            return False
        self._remove(src, sku, qty)
        self._add(dst, sku, qty)
        return True


def _dispatch(ledger, ev):
    """Apply one validated event. Returns False only for a rejected transfer."""
    etype = ev["type"]
    if etype == "receive":
        ledger.receive(ev["sku"], ev["qty"], ev["loc"])
    elif etype == "ship":
        ledger.ship(ev["sku"], ev["qty"], ev["loc"])
    elif etype == "return":
        ledger.return_stock(ev["sku"], ev["qty"])
    elif etype == "adjust":
        ledger.adjust(ev["sku"], ev["qty"], ev["loc"])
    elif etype == "transfer":
        return ledger.transfer(ev["sku"], ev["qty"], ev["src"], ev["dst"])
    return True


def _export(ledger, rejected):
    """Build the output with fresh containers; omit zero SKUs and empty locations."""
    stock = {}
    for loc, by_sku in ledger.stock.items():
        kept = {sku: qty for sku, qty in by_sku.items() if qty > 0}
        if kept:
            stock[loc] = kept
    backorders = [{"sku": bo["sku"], "qty": bo["qty"]} for bo in ledger.backorders]
    return {
        "stock": stock,
        "backorders": backorders,
        "errors": sorted(rejected),
    }


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def apply_events(events: list[dict]) -> dict:
    """Apply a batch of stock events and return the end state.

    Each event is a dict with "type", "sku", "qty", and "ts", plus:
      - "loc" for receive, ship, and adjust
      - "src" and "dst" for transfer
      - nothing extra for return (any "loc" is ignored)

    Processing:
      1. Each event is validated on its own. Invalid events are rejected.
      2. Valid events are sorted by (ts, original index), so timestamp order
         applies and ties keep list order.
      3. Events are applied in that order. A transfer with insufficient
         source stock is rejected and changes nothing.

    Returns a dict with:
      "stock":      {loc: {sku: qty}}, with zero SKUs and empty locations omitted
      "backorders": [{"sku": str, "qty": int}, ...], oldest first
      "errors":     sorted list of original list indexes of rejected events

    SKUs are normalized to uppercase with surrounding whitespace removed.
    The input list and its dicts are never modified.
    """
    rejected = set()
    valid = []
    for index, raw in enumerate(events):
        norm = _validate(raw)
        if norm is None:
            rejected.add(index)
        else:
            valid.append((norm["ts"], index, norm))

    valid.sort(key=lambda item: (item[0], item[1]))

    ledger = _Ledger()
    for _ts, index, ev in valid:
        if not _dispatch(ledger, ev):
            rejected.add(index)

    return _export(ledger, rejected)
