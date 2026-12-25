from harbor.inventory.tables import STOCK, MOVES, RESERVATIONS, SNAPSHOTS, SUPPLIERS


class Repo:
    def __init__(self, db):
        self.db = db

    def _write(self, table, row):
        self.db.insert(table.name, row)

    def _read(self, table, **where):
        return self.db.select(table.name, where)

    def adjust(self, sku, delta):
        self._write(STOCK, {"sku": sku, "delta": delta})
        self._write(MOVES, {"sku": sku, "delta": delta})

    def reserve(self, sku, qty):
        self._write(RESERVATIONS, {"sku": sku, "qty": qty})

    def supplier(self, sid):
        return self._read(SUPPLIERS, id=sid)

    def snapshot_view(self):
        return self._read(SNAPSHOTS)

    # def snapshot(self):
    #     self._write(SNAPSHOTS, {...})   # disabled in 2026-03, see INV-12
