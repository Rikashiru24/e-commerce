from flask import render_template
from app.admin import admin_bp
from utils.decorators import admin_required


from flask import request, render_template, redirect, url_for, flash
from app.models import Category, Product
import uuid
import boto3
from botocore.exceptions import BotoCoreError, ClientError
from werkzeug.utils import secure_filename
from sqlalchemy.exc import SQLAlchemyError
from app import db
import os

s3 = boto3.client(
    "s3",
    aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
    aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
    region_name=os.getenv("AWS_REGION"),
)

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}


def is_allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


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

    image_url = f"https://{bucket}.s3.{region}about:sanitized{s3_key}"
    return image_url, s3_key


def delete_from_s3(s3_key):
    if not s3_key:
        return
    try:
        s3.delete_object(Bucket=os.getenv("AWS_BUCKET_NAME"), Key=s3_key)
    except (BotoCoreError, ClientError) as e:
        # Log this in production so you can clean up orphaned files later
        print(f"Failed to delete orphaned S3 object {s3_key}: {e}")


@admin_bp.route("/", methods=["GET"])
@admin_required
def admin_dashboard(payload):
    return render_template("admin/dashboard.html")


@admin_bp.route("/manage-product", methods=["GET"])
@admin_required
def product_page(payload):
    categories = Category.query.order_by(Category.name.asc()).all()
    return render_template("admin/products.html", categories=categories)


@admin_bp.route("/create-products", methods=["POST"])
@admin_required
def create_products(payload):
    product_name = request.form.get("product-name")
    price = request.form.get("price")
    stock = request.form.get("stock", 0)
    image_file = request.files.get("image")
    selected_category = request.form.get("category-name")
    new_category = request.form.get("new-category", "").strip()

    category = None

    if selected_category == "new":
        if not new_category:
            flash("Please enter a new category name.", "danger")
            return redirect(url_for("admin.product_page"))

        category = Category.query.filter_by(name=new_category).first()
        if not category:
            category = Category(name=new_category)
            db.session.add(category)
            db.session.flush()
    else:
        category = Category.query.get(int(selected_category))

    if not product_name or not price or not selected_category:
        flash("Please fill in all required fields.", "danger")
        return redirect(url_for("admin.product_page"))

    if (
        image_file
        and image_file.filename != ""
        and not is_allowed_file(image_file.filename)
    ):
        flash(
            "Invalid image type. Only PNG, JPG, JPEG, and WEBP are allowed.", "danger"
        )
        return redirect(url_for("admin.product_page"))

    uploaded_s3_key = None
    image_url = "default.png"

    try:
        if image_file and image_file.filename != "":
            image_url, uploaded_s3_key = upload_to_s3(image_file)

        new_product = Product(
            name=product_name,
            price=price,
            stock=int(stock),
            image_filename=image_url,
            category_id=category.id if category else int(selected_category),
        )
        db.session.add(new_product)
        db.session.commit()

        flash("Product created successfully!", "success")
        return redirect(url_for("admin.product_page"))
    except (BotoCoreError, ClientError) as s3_err:
        flash(f"Image upload failed: {str(s3_err)}", "danger")
        return redirect(url_for("admin.product_page"))

    except (SQLAlchemyError, ValueError) as db_err:
        db.session.rollback()
        if uploaded_s3_key:
            delete_from_s3(uploaded_s3_key)
        flash(f"Error: {str(db_err)}", "error")

        flash("Failed to save product. All changes were rolled back.", "danger")
        return redirect(url_for("admin.product_page"))
