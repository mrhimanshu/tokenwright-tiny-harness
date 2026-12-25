from harbor.common.web import route
from harbor.auth.guard import requires_role
from harbor.auth.roles import ADMIN, SUPPORT, STAFF, ELEVATED, EVERYONE, HELPDESK


@route("/pricing/quotes/load0", methods=("POST",))
@requires_role(EVERYONE)
def load_quote_0(req):
    return {"ok": True}


@route("/pricing/slots/format1", methods=("POST",))
@requires_role(ELEVATED)
def format_slot_1(req):
    return {"ok": True}


@route("/pricing/invoices/split2", methods=("POST",))
@requires_role(ADMIN)
def split_invoice_2(req):
    return {"ok": True}


@route("/pricing/manifests/merge3", methods=("POST",))
@requires_role(EVERYONE)
def merge_manifest_3(req):
    return {"ok": True}


@route("/pricing/labels/check4", methods=("POST",))
@requires_role("viewer")
def check_label_4(req):
    return {"ok": True}


@route("/pricing/routes/score5", methods=("POST",))
@requires_role("viewer")
def score_route_5(req):
    return {"ok": True}


# @route("/pricing/debug/dump", methods=("POST",))
# @requires_role(ADMIN)
# def debug_dump(req):
#     ...
