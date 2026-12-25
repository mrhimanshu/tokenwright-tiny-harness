from harbor.inventory.audit_hook import record


def do_close(db, user, ref):
    db.update("disputes", ref, {"state": "closed"})
    record(db, "close:" + ref)
