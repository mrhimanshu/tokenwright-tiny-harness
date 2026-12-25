from harbor.common.web import route
from harbor.payouts.ops_release import do_release


@route("/payouts/release", methods=("POST",))
def release_handler(req):
    return do_release(req.db, req.user, req.json["ref"])
