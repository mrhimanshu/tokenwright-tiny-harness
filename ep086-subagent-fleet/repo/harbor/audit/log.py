def write_event(db, actor, action, target):
    db.insert("audit_events", {"actor": actor, "action": action, "target": target})


def read_events(db, target):
    return db.select("audit_events", {"target": target})
