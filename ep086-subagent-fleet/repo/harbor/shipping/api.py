from harbor.common.web import route
from harbor.auth.guard import requires_role
from harbor.auth.roles import ADMIN, SUPPORT, STAFF, ELEVATED, EVERYONE, HELPDESK


@route("/shipping/labels/resolve0", methods=("POST",))
@requires_role(HELPDESK)
def resolve_label_0(req):
    return {"ok": True}


@route("/shipping/routes/split1", methods=("POST",))
@requires_role(SUPPORT)
def split_route_1(req):
    return {"ok": True}


@route("/shipping/orders/flag2", methods=("POST",))
@requires_role(HELPDESK)
def flag_order_2(req):
    return {"ok": True}


@route("/shipping/labels/group3", methods=("POST",))
@requires_role("admin")
def group_label_3(req):
    return {"ok": True}


@route("/shipping/rules/format4", methods=("POST",))
@requires_role("admin")
def format_rule_4(req):
    return {"ok": True}


# @route("/shipping/debug/dump", methods=("POST",))
# @requires_role(ADMIN)
# def debug_dump(req):
#     ...
