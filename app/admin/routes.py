from app.admin import admin_bp
from flask import request, render_template, redirect, url_for, flash
from app.models import Category, Product
import uuid
import boto3
from botocore.exceptions import BotoCoreError, ClientError
from werkzeug.utils import secure_filename
from sqlalchemy.exc import SQLAlchemyError
from app import db


@admin_bp.route("/create-products", methods=["POST", "GET"])
def create_products():
    if request.method == "GET":
        categories = Category.query.order_by(Category.name.asc()).all()
        return render_template("products/create.html", categories=categories)
    if request.method == "POST":
        product_name = request.form.get("product-name")
        price = request.form.get("price")
        stock = request.form.get("stock")
        # image_filename = req
        category_id = request.form.get("category_id")
