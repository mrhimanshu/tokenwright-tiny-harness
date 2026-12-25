from harbor.common.web import route
from harbor.auth.guard import requires_role
from harbor.auth.roles import ADMIN, SUPPORT, STAFF, ELEVATED, EVERYONE, HELPDESK


@route("/auth/labels/split0", methods=("POST",))
@requires_role(SUPPORT)
def split_label_0(req):
    return {"ok": True}


@route("/auth/batchs/load1", methods=("POST",))
@requires_role(HELPDESK)
def load_batch_1(req):
    return {"ok": True}


@route("/auth/rules/load2", methods=("POST",))
@requires_role(EVERYONE)
def load_rule_2(req):
    return {"ok": True}


@route("/auth/batchs/merge3")
def merge_batch_3(req):
    return {"ok": True}


@route("/auth/invoices/resolve4", methods=("POST",))
@requires_role("ops")
def resolve_invoice_4(req):
    return {"ok": True}


@route("/auth/manifests/sync5", methods=("POST",))
@requires_role(SUPPORT)
def sync_manifest_5(req):
    return {"ok": True}


# @route("/auth/debug/dump", methods=("POST",))
# @requires_role(ADMIN)
# def debug_dump(req):
#     ...
