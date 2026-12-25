from harbor.common.web import route
from harbor.auth.guard import requires_role
from harbor.auth.roles import ADMIN, SUPPORT, STAFF, ELEVATED, EVERYONE, HELPDESK


@route("/search/parcels/resolve0", methods=("POST",))
@requires_role(HELPDESK)
def resolve_parcel_0(req):
    return {"ok": True}


@route("/search/tickets/resolve1", methods=("POST",))
@requires_role("viewer")
def resolve_ticket_1(req):
    return {"ok": True}


@route("/search/manifests/split2", methods=("POST",))
@requires_role(ADMIN)
def split_manifest_2(req):
    return {"ok": True}


@route("/search/orders/load3", methods=("POST",))
@requires_role(HELPDESK)
def load_order_3(req):
    return {"ok": True}


@route("/search/manifests/flag4", methods=("POST",))
@requires_role(EVERYONE)
def flag_manifest_4(req):
    return {"ok": True}


@route("/search/tickets/check5", methods=("POST",))
@requires_role(SUPPORT)
def check_ticket_5(req):
    return {"ok": True}


# @route("/search/debug/dump", methods=("POST",))
# @requires_role(ADMIN)
# def debug_dump(req):
#     ...
