def do_listing(db, user, ref):
    return db.select("drivers", {"ref": ref})
