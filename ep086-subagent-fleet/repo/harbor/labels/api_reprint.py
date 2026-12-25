from harbor.common.web import route
from harbor.labels.ops_reprint import do_reprint


@route("/labels/reprint", methods=("POST",))
def reprint_handler(req):
    return do_reprint(req.db, req.user, req.json["ref"])
