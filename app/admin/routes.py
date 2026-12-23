import os
import uuid
import boto3

from datetime import datetime, time, timezone
from decimal import Decimal

from flask import request, render_template, redirect, url_for, flash
from botocore.exceptions import BotoCoreError, ClientError
from werkzeug.utils import secure_filename

from sqlalchemy import func, or_, desc
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import selectinload, joinedload

from app.extensions import db
from app.admin import admin_bp

from app.models import (
    Product,
    Category,
    CartItem,
    Order,
    OrderItem,
    OrderStatus,
    PaymentStatus,
    User
)

from app.shop.routes import (
    OrderError,
    change_order_status,
    check_order_form
)

from utils.decorators import admin_required

s3 = boto3.client(
    "s3",
    aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
    aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
    region_name=os.getenv("AWS_REGION"),
)

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}


def is_allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def product_image_error(image_file):
    if image_file is None or not image_file.filename:
        return None

    if not is_allowed_file(image_file.filename):
        return "Invalid image type. Only PNG, JPG, JPEG, and WEBP are allowed."

    first_byte = image_file.stream.read(1)
    image_file.stream.seek(0)
    if not first_byte:
        return "The selected image is empty. Choose a non-empty image."

    return None


def upload_to_s3(file):
    bucket = os.getenv("AWS_BUCKET_NAME")
    region = os.getenv("AWS_REGION")

    ext = os.path.splitext(secure_filename(file.filename))[1].lower()
    s3_key = f"products/{uuid.uuid4().hex}{ext}"

    s3.upload_fileobj(
        file,
        bucket,
        s3_key,
        ExtraArgs={"ContentType": file.content_type},
    )

    image_url = f"https://{bucket}.s3.{region}.amazonaws.com/{s3_key}"
    return image_url, s3_key


def delete_from_s3(s3_key):
    if not s3_key:
        return
    try:
        s3.delete_object(Bucket=os.getenv("AWS_BUCKET_NAME"), Key=s3_key)
    except (BotoCoreError, ClientError) as e:
        print(f"Failed to delete orphaned S3 object {s3_key}: {e}")


@admin_bp.route("/", methods=["GET"])
@admin_required
def admin_dashboard(payload):
    # 1. Payments Summary (SUM of total_amount grouped by payment_status)
    payment_rows = db.session.execute(
        db.select(
            Order.payment_status,
            func.coalesce(func.sum(Order.total_amount), 0).label("total"),
        ).group_by(Order.payment_status)
    ).all()

    payment_totals = {row.payment_status: row.total for row in payment_rows}
    collected_payments = payment_totals.get(PaymentStatus.COLLECTED, 0)
    pending_payments = payment_totals.get(PaymentStatus.PENDING_COLLECTION, 0)

    # 2. Orders Summary (COUNT grouped by order_status in 1 single query)
    order_rows = db.session.execute(
        db.select(
            Order.order_status,
            func.count(Order.id).label("count"),
        ).group_by(Order.order_status)
    ).all()

    order_counts = {row.order_status: row.count for row in order_rows}
    total_pending_orders = order_counts.get(OrderStatus.PENDING, 0)
    total_confirmed_orders = order_counts.get(OrderStatus.CONFIRMED, 0)
    total_shipped_orders = order_counts.get(OrderStatus.SHIPPED, 0)
    total_delivered_orders = order_counts.get(OrderStatus.DELIVERED, 0)
    total_cancelled_orders = order_counts.get(OrderStatus.CANCELLED, 0)

    # 3. Total Products Count
    total_products = db.session.execute(db.select(func.count(Product.id))).scalar() or 0

    # 4. Low Stock Products (e.g., stock <= 5, joined with Category name)
    low_stocks = db.session.execute(
        db.select(
            Product.id,
            Product.name.label("product_name"),
            Product.stock,
            Product.price,
            Category.name.label("category_name"),
        )
        .join(Category, Product.category_id == Category.id)
        .where(Product.stock <= 5)
        .order_by(Product.stock.asc())
    ).all()

    # 5. Best-Selling Products (excluding Cancelled orders)
    best_selling = db.session.execute(
        db.select(
            Product.id,
            Product.name.label("product_name"),
            Product.price,
            func.sum(OrderItem.quantity).label("total_sold"),
            func.sum(OrderItem.quantity * OrderItem.price_at_purchase).label(
                "total_revenue"
            ),
        )
        .join(OrderItem, OrderItem.product_id == Product.id)
        .join(Order, OrderItem.order_id == Order.id)
        .where(Order.order_status != OrderStatus.CANCELLED)
        .group_by(Product.id, Product.name, Product.price)
        .order_by(func.sum(OrderItem.quantity).desc())
        .limit(5)
    ).all()

    context = {
        "collected_payments": collected_payments,
        "pending_payments": pending_payments,
        "orders": {
            "total_pending_orders": total_pending_orders,
            "total_confirmed_orders": total_confirmed_orders,
            "total_shipped_orders": total_shipped_orders,
            "total_delivered_orders": total_delivered_orders,
            "total_cancelled_orders": total_cancelled_orders,
        },
        "total_products": total_products,
        "low_stocks": low_stocks,
        "best_selling": best_selling,
    }
    return render_template("admin/dashboard.html", **context)


@admin_bp.route("/manage-product", methods=["GET"])
@admin_required
def product_page(payload):
    # 1. Fetch categories for the dropdown
    categories = (
        db.session.execute(db.select(Category).order_by(Category.name.asc()))
        .scalars()
        .all()
    )

    # 2. Fetch products joined with category name
    products = db.session.execute(
        db.select(
            Product.id,
            Product.name.label("product_name"),
            Product.price,
            Product.stock,
            Product.image_filename,
            Product.category_id,
            Category.name.label("category_name"),
        )
        .join(Category, Product.category_id == Category.id)
        .order_by(Product.id.desc())
    ).all()
    
        # Product Statistics
    product_count = (
        db.session.execute(
            db.select(func.count(Product.id))
        ).scalar() or 0
    )

    in_stock_count = (
        db.session.execute(
            db.select(func.count(Product.id))
            .where(Product.stock > 0)
        ).scalar() or 0
    )

    out_of_stock = (
        db.session.execute(
            db.select(func.count(Product.id))
            .where(Product.stock == 0)
        ).scalar() or 0
    )

    category_count = (
        db.session.execute(
            db.select(func.count(Category.id))
        ).scalar() or 0
    )
    
    return render_template(
        "admin/products.html",
        categories=categories,
        products=products,
        product_count=product_count,
        in_stock_count=in_stock_count,
        out_of_stock=out_of_stock,
        category_count=category_count
    )

@admin_bp.route("/orders", methods=["GET"])
@admin_required
def orders_page(payload):

    search = request.args.get("q", "").strip()
    selected_status = request.args.get("status", "").strip()

    query = (
        db.select(Order)
        .join(User, Order.user_id == User.id)
        .options(
            selectinload(Order.user),
            selectinload(Order.items).selectinload(OrderItem.product)
        )
    )

    if search:
        pattern = f"%{search}%"

        search_conditions = [
            User.first_name.ilike(pattern),
            User.last_name.ilike(pattern),
            User.email.ilike(pattern)
        ]

        if search.isdigit():
            search_conditions.append(Order.id == int(search))

        query = query.where(or_(*search_conditions))

    if selected_status:
        try:
            status = OrderStatus[selected_status]
            query = query.where(Order.order_status == status)
        except KeyError:
            selected_status = ""

    page = request.args.get("page", 1, type=int)
    if not page or page < 1:
        page = 1

    pagination = db.paginate(
        query.order_by(Order.created_at.desc()),
        page=page,
        per_page=10,
        error_out=False
    )

    return render_template(
        "admin/orders.html",
        orders=pagination.items,
        search=search,
        selected_status=selected_status,
        pagination=pagination
    )



@admin_bp.route("/orders/<int:order_id>", methods=["GET"])
@admin_required
def order_details(payload, order_id):

    order = db.session.execute(
        db.select(Order)
        .options(
            selectinload(Order.user),
            selectinload(Order.items).selectinload(OrderItem.product)
        )
        .where(Order.id == order_id)
    ).scalar_one_or_none()

    if not order:
        flash("Order not found.", "danger")
        return redirect(url_for("admin.orders_page"))

    pagination = db.paginate(
        db.select(Order)
        .options(
            selectinload(Order.user),
            selectinload(Order.items).selectinload(OrderItem.product)
        )
        .order_by(Order.created_at.desc()),
        page=1,
        per_page=10,
        error_out=False
    )

    return render_template(
        "admin/orders.html",
        orders=pagination.items,
        selected_order=order,
        pagination=pagination,
        search="",
        selected_status=""
    )

    
@admin_bp.route("/orders/update-status/<int:order_id>", methods=["POST"])
@admin_required
def update_order_status(payload, order_id):

    try:

        check_order_form()

        raw_status = request.form.get(
            "order_status", ""
        ).strip()

        target = OrderStatus.__members__.get(
            raw_status.upper()
        )

        if target is None:
            raise OrderError("Invalid order status.")

        if "payment_status" in request.form:
            raise OrderError("Invalid order status.")

        change_order_status(
            order_id,
            target,
            customer_id=None
        )

        db.session.commit()

        if target == OrderStatus.CANCELLED:

            flash(
                "Order cancelled and stock restored.",
                "success"
            )

        elif target == OrderStatus.DELIVERED:

            flash(
                "Order delivered and COD collected.",
                "success"
            )

        else:

            flash(
                "Order status updated successfully.",
                "success"
            )

    except OrderError as exc:

        db.session.rollback()
        flash(str(exc), "danger")

    except SQLAlchemyError:

        db.session.rollback()

        flash(
            "Unable to update the order. Please try again.",
            "danger"
        )

    return redirect(
        url_for("admin.orders_page"),
        code=303
    )

     
@admin_bp.route("/reports", methods=["GET"])
@admin_required
def reports_page(payload):
    return redirect(url_for("admin.sale_reports"))


@admin_bp.route("/create-products", methods=["POST"])
@admin_required
def create_products(payload):
    product_name = (request.form.get("product-name") or "").strip()
    raw_price = (request.form.get("price") or "").strip()
    raw_stock = request.form.get("stock", "").strip()
    image_file = request.files.get("image")
    selected_category = request.form.get("category-name")
    new_category = request.form.get("new-category", "").strip()

    if not product_name or not raw_price or not selected_category:
        flash("Please fill in all required fields.", "danger")
        return redirect(url_for("admin.product_page"))

    if len(product_name) > 150:
        flash("Product name must not exceed 150 characters.", "danger")
        return redirect(url_for("admin.product_page"))

    try:
        price = Decimal(raw_price)
        if price < Decimal("0.01"):
            raise ValueError
    except Exception:
        flash("Please enter a valid price of at least 0.01.", "danger")
        return redirect(url_for("admin.product_page"))

    try:
        stock = int(raw_stock)
        if stock < 0:
            raise ValueError
    except (ValueError, TypeError):
        flash("Stock must be a non-negative whole number.", "danger")
        return redirect(url_for("admin.product_page"))

    category = None
    if selected_category == "new":
        if not new_category or len(new_category) > 80:
            flash("Please enter a valid category name (1-80 characters).", "danger")
            return redirect(url_for("admin.product_page"))

        category = Category.query.filter(func.lower(Category.name) == new_category.lower()).first()
        if not category:
            category = Category(name=new_category)
            db.session.add(category)
            db.session.flush()
    else:
        try:
            category = db.session.get(Category, int(selected_category))
        except (ValueError, TypeError):
            category = None

    if not category:
        flash("Please select a valid category.", "danger")
        return redirect(url_for("admin.product_page"))

    image_error = product_image_error(image_file)
    if image_error:
        flash(image_error, "danger")
        return redirect(url_for("admin.product_page"))

    uploaded_s3_key = None
    image_url = "default.png"

    try:
        if image_file and image_file.filename != "":
            image_url, uploaded_s3_key = upload_to_s3(image_file)

        new_product = Product(
            name=product_name,
            price=price,
            stock=stock,
            image_filename=image_url,
            category_id=category.id,
        )
        db.session.add(new_product)
        db.session.commit()

        flash("Product created successfully!", "success")
        return redirect(url_for("admin.product_page"))

    except (BotoCoreError, ClientError) as s3_err:
        db.session.rollback()
        flash(f"Image upload failed: {str(s3_err)}", "danger")
        return redirect(url_for("admin.product_page"))

    except (SQLAlchemyError, ValueError):
        db.session.rollback()
        if uploaded_s3_key:
            delete_from_s3(uploaded_s3_key)
        flash("Failed to save product. All changes were rolled back.", "danger")
        return redirect(url_for("admin.product_page"))



@admin_bp.route("/products/update/<int:product_id>", methods=["POST"])
@admin_required
def update_product(payload, product_id):
    product = db.session.get(Product, product_id)
    if not product:
        flash("Product doesn't exist in the database.", "danger")
        return redirect(url_for("admin.product_page"))

    product_name = (request.form.get("product-name") or "").strip()
    raw_price = (request.form.get("price") or "").strip()
    raw_stock = (request.form.get("stock") or "").strip()
    raw_category_id = (request.form.get("category_id") or "").strip()
    image_file = request.files.get("image")

    if not product_name or len(product_name) > 150:
        flash("Please enter a valid product name (1-150 characters).", "danger")
        return redirect(url_for("admin.product_page"))

    try:
        price = Decimal(raw_price)
        if price < Decimal("0.01"):
            raise ValueError("Price must be at least 0.01.")
    except Exception:
        flash("Please enter a valid positive price.", "danger")
        return redirect(url_for("admin.product_page"))

    try:
        stock = int(raw_stock)
        if stock < 0:
            raise ValueError("Stock cannot be negative.")
    except (ValueError, TypeError):
        flash("Stock must be a non-negative whole number.", "danger")
        return redirect(url_for("admin.product_page"))

    try:
        category = db.session.get(Category, int(raw_category_id))
    except (ValueError, TypeError):
        category = None

    if not category:
        flash("Please select a valid category.", "danger")
        return redirect(url_for("admin.product_page"))

    image_error = product_image_error(image_file)
    if image_error:
        flash(image_error, "danger")
        return redirect(url_for("admin.product_page"))

    uploaded_s3_key = None
    old_image_url = product.image_filename
    image_url = old_image_url

    try:
        if image_file and image_file.filename != "":
            image_url, uploaded_s3_key = upload_to_s3(image_file)

        product.name = product_name
        product.price = price
        product.stock = stock
        product.image_filename = image_url
        product.category_id = category.id

        db.session.commit()

        if uploaded_s3_key and old_image_url and ".amazonaws.com/" in old_image_url:
            old_s3_key = old_image_url.split(".amazonaws.com/", 1)[1]
            delete_from_s3(s3_key=old_s3_key)

        flash("Product updated successfully.", "success")
        return redirect(url_for("admin.product_page"))

    except (BotoCoreError, ClientError) as s3_err:
        db.session.rollback()
        flash(f"Image upload failed: {str(s3_err)}", "danger")
        return redirect(url_for("admin.product_page"))

    except (SQLAlchemyError, ValueError) as db_err:
        db.session.rollback()
        if uploaded_s3_key:
            delete_from_s3(uploaded_s3_key)
        flash(f"Failed to update product: {str(db_err)}", "danger")
        return redirect(url_for("admin.product_page"))

#Delete products
@admin_bp.route("/delete-product", methods=["POST"])
@admin_required
def delete_product(payload):
    product_id = request.form.get("product_id", type=int)

    if not product_id:
        flash("Invalid product selected.", "danger")
        return redirect(url_for("admin.product_page"))

    product = db.session.get(Product, product_id)

    if not product:
        flash("Product not found.", "danger")
        return redirect(url_for("admin.product_page"))

    existing_order = OrderItem.query.filter_by(product_id=product.id).first()

    if existing_order:
        flash(
            "This product cannot be deleted because it is linked to existing orders.",
            "warning"
        )
        return redirect(url_for("admin.product_page"))

    image_url = product.image_filename

    try:
        CartItem.query.filter_by(product_id=product.id).delete(synchronize_session=False)
        db.session.delete(product)
        db.session.commit()

        if image_url and ".amazonaws.com/" in image_url:
            delete_from_s3(image_url.split(".amazonaws.com/", 1)[1])

        flash("Product deleted successfully!", "success")

    except SQLAlchemyError:
        db.session.rollback()
        flash("Failed to delete product. Please try again.", "danger")

    return redirect(url_for("admin.product_page"))

            

@admin_bp.route("/sale/reports", methods=["GET"])
@admin_required
def sale_reports(payload):

    start_date_str = (request.args.get("start_date") or "").strip()
    end_date_str = (request.args.get("end_date") or "").strip()
    status_filter = (request.args.get("status") or "").strip()

    filters = []

    try:
        start_date = (
            datetime.strptime(start_date_str, "%Y-%m-%d").date()
            if start_date_str else None
        )

        end_date = (
            datetime.strptime(end_date_str, "%Y-%m-%d").date()
            if end_date_str else None
        )

    except ValueError:

        flash("Please enter a valid date.", "danger")
        return redirect(url_for("admin.sale_reports"))

    if start_date and end_date and start_date > end_date:

        flash("Start date cannot be later than end date.", "danger")
        return redirect(url_for("admin.sale_reports"))

    if start_date:

        start_dt = datetime.combine(
            start_date,
            time.min,
            tzinfo=timezone.utc
        )

        filters.append(Order.created_at >= start_dt)

    if end_date:

        end_dt = datetime.combine(
            end_date,
            time.max,
            tzinfo=timezone.utc
        )

        filters.append(Order.created_at <= end_dt)

    valid_statuses = {
        status.value: status for status in OrderStatus
    }

    if status_filter:

        if status_filter not in valid_statuses:

            flash("Invalid order status selected.", "danger")
            return redirect(url_for("admin.sale_reports"))

        filters.append(
            Order.order_status == valid_statuses[status_filter]
        )

    active_order_filters = [
        *filters,
        Order.order_status != OrderStatus.CANCELLED
    ]

    total_revenue = (
        db.session.query(
            func.coalesce(
                func.sum(Order.total_amount),
                Decimal("0.00")
            )
        )
        .filter(*active_order_filters)
        .scalar()
    )

    collected_revenue = (
        db.session.query(
            func.coalesce(
                func.sum(Order.total_amount),
                Decimal("0.00")
            )
        )
        .filter(
            *active_order_filters,
            Order.payment_status == PaymentStatus.COLLECTED
        )
        .scalar()
    )

    pending_collection = (
        db.session.query(
            func.coalesce(
                func.sum(Order.total_amount),
                Decimal("0.00")
            )
        )
        .filter(
            *active_order_filters,
            Order.payment_status == PaymentStatus.PENDING_COLLECTION
        )
        .scalar()
    )

    total_orders = (
        db.session.query(func.count(Order.id))
        .filter(*active_order_filters)
        .scalar()
    )

    cancelled_orders = (
        db.session.query(func.count(Order.id))
        .filter(
            *filters,
            Order.order_status == OrderStatus.CANCELLED
        )
        .scalar()
    )

    avg_order_value = (
        total_revenue / total_orders
        if total_orders > 0
        else Decimal("0.00")
    )

    top_products = (
        db.session.query(
            Product.id.label("product_id"),
            Product.name.label("product_name"),
            Product.image_filename.label("image_filename"),
            Category.name.label("category_name"),
            func.coalesce(
                func.sum(OrderItem.quantity),
                0
            ).label("units_sold"),
            func.coalesce(
                func.sum(
                    OrderItem.quantity * OrderItem.price_at_purchase
                ),
                Decimal("0.00")
            ).label("revenue")
        )
        .join(
            OrderItem,
            OrderItem.product_id == Product.id
        )
        .join(
            Order,
            Order.id == OrderItem.order_id
        )
        .outerjoin(
            Category,
            Category.id == Product.category_id
        )
        .filter(*active_order_filters)
        .group_by(
            Product.id,
            Product.name,
            Product.image_filename,
            Category.name
        )
        .order_by(desc("revenue"))
        .limit(10)
        .all()
    )

    category_sales = (
        db.session.query(
            Category.id.label("category_id"),
            Category.name.label("category_name"),
            func.coalesce(
                func.sum(OrderItem.quantity),
                0
            ).label("units_sold"),
            func.coalesce(
                func.sum(
                    OrderItem.quantity * OrderItem.price_at_purchase
                ),
                Decimal("0.00")
            ).label("revenue")
        )
        .join(
            Product,
            Product.category_id == Category.id
        )
        .join(
            OrderItem,
            OrderItem.product_id == Product.id
        )
        .join(
            Order,
            Order.id == OrderItem.order_id
        )
        .filter(*active_order_filters)
        .group_by(
            Category.id,
            Category.name
        )
        .order_by(desc("revenue"))
        .all()
    )

    daily_sales = (
        db.session.query(
            func.date(Order.created_at).label("sale_date"),
            func.count(Order.id).label("order_count"),
            func.coalesce(
                func.sum(Order.total_amount),
                Decimal("0.00")
            ).label("revenue")
        )
        .filter(*active_order_filters)
        .group_by(func.date(Order.created_at))
        .order_by(func.date(Order.created_at).asc())
        .all()
    )

    status_breakdown = (
        db.session.query(
            Order.order_status.label("status"),
            func.count(Order.id).label("count"),
            func.coalesce(
                func.sum(Order.total_amount),
                Decimal("0.00")
            ).label("total")
        )
        .filter(*filters)
        .group_by(Order.order_status)
        .all()
    )

    recent_orders = (
        Order.query.options(
            joinedload(Order.user),
            joinedload(Order.items).joinedload(OrderItem.product)
        )
        .filter(*filters)
        .order_by(Order.created_at.desc())
        .limit(20)
        .all()
    )

    return render_template(
        "admin/sales.html",
        total_revenue=total_revenue,
        collected_revenue=collected_revenue,
        pending_collection=pending_collection,
        total_orders=total_orders,
        cancelled_orders=cancelled_orders,
        avg_order_value=avg_order_value,
        top_products=top_products,
        category_sales=category_sales,
        daily_sales=daily_sales,
        status_breakdown=status_breakdown,
        recent_orders=recent_orders,
        order_statuses=[
            status.value for status in OrderStatus
        ],
        filters={
            "start_date": start_date_str,
            "end_date": end_date_str,
            "status": status_filter
        }
    )