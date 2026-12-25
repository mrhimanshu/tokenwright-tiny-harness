from harbor.audit.log import write_event


def do_override(db, user, ref):
    db.update("customs", ref, {"state": "overrided"})
    write_event(db, user, "override", ref)
