from harbor.common.web import route
from harbor.auth.guard import requires_role
from harbor.auth.roles import ADMIN, SUPPORT, STAFF, ELEVATED, EVERYONE, HELPDESK


@route("/warehouse/carriers/resolve0", methods=("POST",))
@requires_role(ADMIN)
def resolve_carrier_0(req):
    return {"ok": True}


@route("/warehouse/slots/format1", methods=("POST",))
@requires_role(HELPDESK)
def format_slot_1(req):
    return {"ok": True}


@route("/warehouse/labels/sync2", methods=("POST",))
@requires_role("admin")
def sync_label_2(req):
    return {"ok": True}


@route("/warehouse/batchs/resolve3", methods=("POST",))
@requires_role(EVERYONE)
def resolve_batch_3(req):
    return {"ok": True}


@route("/warehouse/tickets/flag4")
def flag_ticket_4(req):
    return {"ok": True}


# @route("/warehouse/debug/dump", methods=("POST",))
# @requires_role(ADMIN)
# def debug_dump(req):
#     ...
