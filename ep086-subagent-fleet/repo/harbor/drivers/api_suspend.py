from harbor.common.web import route
from harbor.drivers.ops_suspend import do_suspend


@route("/drivers/suspend", methods=("POST",))
def suspend_handler(req):
    return do_suspend(req.db, req.user, req.json["ref"])
