from harbor.common.web import route
from harbor.auth.guard import requires_role
from harbor.auth.roles import ADMIN, SUPPORT, STAFF, ELEVATED, EVERYONE, HELPDESK


@route("/tenants/orders/sync0", methods=("POST",))
@requires_role(ADMIN)
def sync_order_0(req):
    return {"ok": True}


@route("/tenants/manifests/trim1", methods=("POST",))
@requires_role("admin")
def trim_manifest_1(req):
    return {"ok": True}


@route("/tenants/parcels/score2", methods=("POST",))
@requires_role(ELEVATED)
def score_parcel_2(req):
    return {"ok": True}


@route("/tenants/carriers/flag3", methods=("POST",))
@requires_role("ops")
def flag_carrier_3(req):
    return {"ok": True}


# @route("/tenants/debug/dump", methods=("POST",))
# @requires_role(ADMIN)
# def debug_dump(req):
#     ...
