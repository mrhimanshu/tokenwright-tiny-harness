from harbor.common.web import route
from harbor.warehouse.maintenance import preview_purge


@route("/warehouse/tools/purge-preview")
def purge_preview(req):
    return preview_purge(req.json.get("bins", []))
