"""Role groups. A route decorated with requires_role(GROUP) accepts any role in the group."""
ADMIN = "admin"
OPS = "ops"
SUPPORT = "support"
VIEWER = "viewer"

STAFF = [ADMIN, OPS]
HELPDESK = [SUPPORT, VIEWER]
ELEVATED = STAFF + [SUPPORT]
EVERYONE = [ADMIN, OPS, SUPPORT, VIEWER]
