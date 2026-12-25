from harbor.inventory.tables import AUDIT


def record(db, event):
    db.insert(AUDIT.name, {"event": event})
