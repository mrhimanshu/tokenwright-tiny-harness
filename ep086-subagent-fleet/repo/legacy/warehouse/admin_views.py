# DEPRECATED: old Flask admin, not imported.
from harbor.warehouse.storage import purge_cold_storage

# @app.route("/admin/warehouse/purge")
def purge_view(req):
    return purge_cold_storage(req.args["bins"])
