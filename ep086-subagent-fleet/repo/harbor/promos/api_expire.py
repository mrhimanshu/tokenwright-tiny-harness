from harbor.common.web import route
from harbor.promos.ops_expire import do_expire


@route("/promos/expire", methods=("POST",))
def expire_handler(req):
    return do_expire(req.db, req.user, req.json["ref"])
