from harbor.common.web import route
from harbor.drivers.ops_listing import do_listing


@route("/drivers/list", methods=("POST",))
def listing_handler(req):
    return do_listing(req.db, req.user, req.json["ref"])
