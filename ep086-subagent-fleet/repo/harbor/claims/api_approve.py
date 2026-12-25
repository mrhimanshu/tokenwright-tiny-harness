from harbor.common.web import route
from harbor.claims.ops_approve import do_approve


@route("/claims/approve", methods=("POST",))
def approve_handler(req):
    return do_approve(req.db, req.user, req.json["ref"])
