from app.admin import admin_bp


@admin_bp.route("/create_products", methods=["POST"])
def create_products():
    pass
