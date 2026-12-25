from harbor.audit.log import read_events


def do_history(db, user, ref):
    return read_events(db, ref)
