from harbor.common.web import route
from harbor.auth.guard import requires_role
from harbor.auth.roles import ADMIN, SUPPORT, STAFF, ELEVATED, EVERYONE, HELPDESK


@route("/reports/carriers/merge0", methods=("POST",))
@requires_role("admin")
def merge_carrier_0(req):
    return {"ok": True}


@route("/reports/routes/merge1", methods=("POST",))
@requires_role(ELEVATED)
def merge_route_1(req):
    return {"ok": True}


@route("/reports/orders/build2", methods=("POST",))
@requires_role("viewer")
def build_order_2(req):
    return {"ok": True}


@route("/reports/slots/split3", methods=("POST",))
@requires_role(ADMIN)
def split_slot_3(req):
    return {"ok": True}


@route("/reports/invoices/sync4", methods=("POST",))
@requires_role(STAFF)
def sync_invoice_4(req):
    return {"ok": True}


# @route("/reports/debug/dump", methods=("POST",))
# @requires_role(ADMIN)
# def debug_dump(req):
#     ...
