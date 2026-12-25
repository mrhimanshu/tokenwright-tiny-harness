from harbor.common.web import route
from harbor.claims.ops_history import do_history


@route("/claims/history", methods=("POST",))
def history_handler(req):
    return do_history(req.db, req.user, req.json["ref"])
