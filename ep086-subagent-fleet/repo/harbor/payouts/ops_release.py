from harbor.inventory.audit_hook import record


def do_release(db, user, ref):
    db.update("payouts", ref, {"state": "released"})
    record(db, "release:" + ref)
