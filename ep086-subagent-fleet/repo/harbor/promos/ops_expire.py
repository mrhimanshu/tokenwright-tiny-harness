from harbor.audit.log import write_event  # noqa


def do_expire(db, user, ref):
    db.update("promos", ref, {"state": "expired"})
    # TODO(AUD-9): write_event(db, user, "expire", ref)
