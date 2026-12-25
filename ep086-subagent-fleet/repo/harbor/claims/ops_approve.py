from harbor.audit.log import write_event


def do_approve(db, user, ref):
    db.update("claims", ref, {"state": "approved"})
    write_event(db, user, "approve", ref)
