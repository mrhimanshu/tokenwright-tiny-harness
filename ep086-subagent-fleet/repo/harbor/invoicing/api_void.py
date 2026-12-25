from harbor.common.web import route
from harbor.invoicing.ops_void import do_void


@route("/invoicing/void", methods=("POST",))
def void_handler(req):
    return do_void(req.db, req.user, req.json["ref"])
