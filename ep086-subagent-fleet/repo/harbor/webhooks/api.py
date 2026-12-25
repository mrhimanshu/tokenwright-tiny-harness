from harbor.common.web import route
from harbor.auth.guard import requires_role
from harbor.auth.roles import ADMIN, SUPPORT, STAFF, ELEVATED, EVERYONE, HELPDESK


@route("/webhooks/labels/sync0", methods=("POST",))
@requires_role("admin")
def sync_label_0(req):
    return {"ok": True}


@route("/webhooks/invoices/merge1", methods=("POST",))
@requires_role("ops")
def merge_invoice_1(req):
    return {"ok": True}


@route("/webhooks/parcels/split2", methods=("POST",))
@requires_role(STAFF)
def split_parcel_2(req):
    return {"ok": True}


# @route("/webhooks/debug/dump", methods=("POST",))
# @requires_role(ADMIN)
# def debug_dump(req):
#     ...
