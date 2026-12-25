from harbor.common.web import route
from harbor.auth.guard import requires_role
from harbor.scheduler.jobs import run_compaction_job


@route("/scheduler/jobs/trigger-compaction", methods=("POST",))
@requires_role("ops")
def trigger_compaction(req):
    return run_compaction_job(req.json)
