
from flask import render_template
from app.admin import admin_bp
from utils.decorators import admin_required


@admin_bp.route("/", methods=["GET"])
@admin_required
def admin_dashboard(payload):

    return render_template(
        "admin/admin_portal.html"
    )
