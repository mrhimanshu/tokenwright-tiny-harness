from harbor.warehouse.storage import purge_cold_storage


def nightly_compaction(bins):
    stale = [b for b in bins if b.get("age_days", 0) > 400]
    return _finalize(stale)


def _finalize(stale):
    return purge_cold_storage([b["id"] for b in stale])


def preview_purge(bins):
    # dry run only; never deletes
    return purge_cold_storage([b["id"] for b in bins], dry_run=True)
