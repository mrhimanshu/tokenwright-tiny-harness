from harbor.common.web import route
from harbor.fleet.ops_retire import do_retire


@route("/fleet/retire", methods=("POST",))
def retire_handler(req):
    return do_retire(req.db, req.user, req.json["ref"])
