def do_preview(db, user, ref):
    return db.select("payouts", {"ref": ref})
