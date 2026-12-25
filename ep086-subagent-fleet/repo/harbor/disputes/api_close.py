from harbor.common.web import route
from harbor.disputes.ops_close import do_close


@route("/disputes/close", methods=("POST",))
def close_handler(req):
    return do_close(req.db, req.user, req.json["ref"])
