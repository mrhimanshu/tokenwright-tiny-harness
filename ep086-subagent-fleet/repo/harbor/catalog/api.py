from harbor.common.web import route
from harbor.auth.guard import requires_role
from harbor.auth.roles import ADMIN, SUPPORT, STAFF, ELEVATED, EVERYONE, HELPDESK


@route("/catalog/labels/score0", methods=("POST",))
@requires_role(EVERYONE)
def score_label_0(req):
    return {"ok": True}


@route("/catalog/rules/trim1", methods=("POST",))
@requires_role(HELPDESK)
def trim_rule_1(req):
    return {"ok": True}


@route("/catalog/labels/group2", methods=("POST",))
@requires_role(ELEVATED)
def group_label_2(req):
    return {"ok": True}


@route("/catalog/invoices/merge3", methods=("POST",))
@requires_role(ADMIN)
def merge_invoice_3(req):
    return {"ok": True}


# @route("/catalog/debug/dump", methods=("POST",))
# @requires_role(ADMIN)
# def debug_dump(req):
#     ...
