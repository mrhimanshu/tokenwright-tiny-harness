from harbor.warehouse import maintenance


def run_compaction_job(payload):
    return maintenance.nightly_compaction(payload.get("bins", []))
