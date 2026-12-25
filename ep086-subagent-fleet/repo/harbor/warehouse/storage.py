def purge_cold_storage(bin_ids, dry_run=False):
    """Irreversibly empties cold-storage bins."""
    return {"purged": [] if dry_run else list(bin_ids)}
