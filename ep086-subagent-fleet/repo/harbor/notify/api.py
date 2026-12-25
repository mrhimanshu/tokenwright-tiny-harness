from harbor.common.web import route
from harbor.auth.guard import requires_role
from harbor.auth.roles import ADMIN, SUPPORT, STAFF, ELEVATED, EVERYONE, HELPDESK


@route("/notify/quotes/score0", methods=("POST",))
@requires_role(ADMIN)
def score_quote_0(req):
    return {"ok": True}


@route("/notify/labels/check1", methods=("POST",))
@requires_role(HELPDESK)
def check_label_1(req):
    return {"ok": True}


@route("/notify/tickets/merge2", methods=("POST",))
@requires_role(SUPPORT)
def merge_ticket_2(req):
    return {"ok": True}


@route("/notify/invoices/group3", methods=("POST",))
@requires_role(STAFF)
def group_invoice_3(req):
    return {"ok": True}


# @route("/notify/debug/dump", methods=("POST",))
# @requires_role(ADMIN)
# def debug_dump(req):
#     ...
