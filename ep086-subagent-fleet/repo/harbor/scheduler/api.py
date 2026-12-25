from harbor.common.web import route
from harbor.auth.guard import requires_role
from harbor.auth.roles import ADMIN, SUPPORT, STAFF, ELEVATED, EVERYONE, HELPDESK


@route("/scheduler/parcels/flag0", methods=("POST",))
@requires_role(ELEVATED)
def flag_parcel_0(req):
    return {"ok": True}


@route("/scheduler/batchs/sync1", methods=("POST",))
@requires_role(ELEVATED)
def sync_batch_1(req):
    return {"ok": True}


@route("/scheduler/batchs/split2", methods=("POST",))
@requires_role("admin")
def split_batch_2(req):
    return {"ok": True}


@route("/scheduler/tickets/build3", methods=("POST",))
@requires_role(HELPDESK)
def build_ticket_3(req):
    return {"ok": True}


@route("/scheduler/routes/trim4", methods=("POST",))
@requires_role(ADMIN)
def trim_route_4(req):
    return {"ok": True}


@route("/scheduler/tickets/resolve5", methods=("POST",))
@requires_role(SUPPORT)
def resolve_ticket_5(req):
    return {"ok": True}


# @route("/scheduler/debug/dump", methods=("POST",))
# @requires_role(ADMIN)
# def debug_dump(req):
#     ...
