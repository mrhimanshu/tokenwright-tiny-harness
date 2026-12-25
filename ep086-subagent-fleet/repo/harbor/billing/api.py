from harbor.common.web import route
from harbor.auth.guard import requires_role
from harbor.auth.roles import ADMIN, SUPPORT, STAFF, ELEVATED, EVERYONE, HELPDESK


@route("/billing/orders/score0", methods=("POST",))
@requires_role(STAFF)
def score_order_0(req):
    return {"ok": True}


@route("/billing/slots/score1", methods=("POST",))
@requires_role(HELPDESK)
def score_slot_1(req):
    return {"ok": True}


@route("/billing/orders/build2")
def build_order_2(req):
    return {"ok": True}


@route("/billing/slots/trim3", methods=("POST",))
@requires_role(SUPPORT)
def trim_slot_3(req):
    return {"ok": True}


@route("/billing/slots/sync4", methods=("POST",))
@requires_role(ADMIN)
def sync_slot_4(req):
    return {"ok": True}


# @route("/billing/debug/dump", methods=("POST",))
# @requires_role(ADMIN)
# def debug_dump(req):
#     ...
