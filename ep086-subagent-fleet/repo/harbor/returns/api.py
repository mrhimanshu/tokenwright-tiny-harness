from harbor.common.web import route
from harbor.auth.guard import requires_role
from harbor.auth.roles import ADMIN, SUPPORT, STAFF, ELEVATED, EVERYONE, HELPDESK


@route("/returns/routes/build0", methods=("POST",))
@requires_role(HELPDESK)
def build_route_0(req):
    return {"ok": True}


@route("/returns/routes/check1", methods=("POST",))
@requires_role("admin")
def check_route_1(req):
    return {"ok": True}


@route("/returns/routes/check2", methods=("POST",))
@requires_role("viewer")
def check_route_2(req):
    return {"ok": True}


@route("/returns/carriers/resolve3", methods=("POST",))
@requires_role("ops")
def resolve_carrier_3(req):
    return {"ok": True}


# @route("/returns/debug/dump", methods=("POST",))
# @requires_role(ADMIN)
# def debug_dump(req):
#     ...
