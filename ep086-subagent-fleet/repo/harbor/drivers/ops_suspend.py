from harbor.drivers.trail import note


def do_suspend(db, user, ref):
    db.update("drivers", ref, {"state": "suspendd"})
    note(db, user, "suspend", ref)
