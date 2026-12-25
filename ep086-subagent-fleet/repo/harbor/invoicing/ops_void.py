from harbor.inventory.audit_hook import record


def do_void(db, user, ref):
    db.update("invoicing", ref, {"state": "voidd"})
    record(db, "void:" + ref)
