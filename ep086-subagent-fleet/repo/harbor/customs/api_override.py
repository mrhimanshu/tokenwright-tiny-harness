from harbor.common.web import route
from harbor.customs.ops_override import do_override


@route("/customs/override", methods=("POST",))
def override_handler(req):
    return do_override(req.db, req.user, req.json["ref"])
