from harbor.common.web import route
from harbor.auth.guard import requires_role
from harbor.auth.roles import ADMIN, SUPPORT, STAFF, ELEVATED, EVERYONE, HELPDESK


@route("/inventory/routes/sync0", methods=("POST",))
@requires_role(STAFF)
def sync_route_0(req):
    return {"ok": True}


@route("/inventory/rules/load1", methods=("POST",))
@requires_role(EVERYONE)
def load_rule_1(req):
    return {"ok": True}


@route("/inventory/quotes/trim2", methods=("POST",))
@requires_role(EVERYONE)
def trim_quote_2(req):
    return {"ok": True}


@route("/inventory/invoices/split3", methods=("POST",))
@requires_role("ops")
def split_invoice_3(req):
    return {"ok": True}


# @route("/inventory/debug/dump", methods=("POST",))
# @requires_role(ADMIN)
# def debug_dump(req):
#     ...
