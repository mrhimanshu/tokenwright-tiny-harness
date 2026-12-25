from harbor.common.web import route
from harbor.payouts.ops_preview import do_preview


@route("/payouts/preview", methods=("POST",))
def preview_handler(req):
    return do_preview(req.db, req.user, req.json["ref"])
