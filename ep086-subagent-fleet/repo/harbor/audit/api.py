from harbor.common.web import route
from harbor.auth.guard import requires_role
from harbor.auth.roles import ADMIN, SUPPORT, STAFF, ELEVATED, EVERYONE, HELPDESK


@route("/audit/invoices/group0", methods=("POST",))
@requires_role(SUPPORT)
def group_invoice_0(req):
    return {"ok": True}


@route("/audit/manifests/trim1", methods=("POST",))
@requires_role("admin")
def trim_manifest_1(req):
    return {"ok": True}


@route("/audit/orders/load2", methods=("POST",))
@requires_role(ELEVATED)
def load_order_2(req):
    return {"ok": True}


# @route("/audit/debug/dump", methods=("POST",))
# @requires_role(ADMIN)
# def debug_dump(req):
#     ...
