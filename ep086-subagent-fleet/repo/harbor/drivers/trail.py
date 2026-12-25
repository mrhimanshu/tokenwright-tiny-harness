from harbor.audit import log as audit_log


def note(db, user, what, ref):
    audit_log.write_event(db, user, what, ref)
