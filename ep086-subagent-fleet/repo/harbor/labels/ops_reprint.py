from harbor.audit.log import read_events


def do_reprint(db, user, ref):
    return read_events(db, ref)
