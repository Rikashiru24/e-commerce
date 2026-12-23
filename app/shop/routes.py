import math
import secrets
from decimal import Decimal
from functools import wraps
from hashlib import sha256

from flask import current_app, flash, redirect, render_template, request, session, url_for
from sqlalchemy import func, or_, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import selectinload

from app.extensions import db
from app.models import (
    Address, CartItem, Category, Order, OrderItem, OrderStatus, PaymentStatus,
    Product, TokenBlocklist, User,
)
from app.shop import shop_bp
from utils.decorators import token_required, verify_access_token


# =========================================
# HOMEPAGE
# =========================================

def storefront_user():
    token = request.cookies.get("access_token")
    if not token:
        return None

    payload = verify_access_token(token)
    if not payload or db.session.get(TokenBlocklist, payload["jti"]):
        return None

    return db.session.get(User, int(payload["sub"]))


@shop_bp.route("/", methods=["GET"])
def homepage():
    user = storefront_user()
    # =========================================
    # SEARCH AND FILTER PARAMETERS
    # =========================================

    search = request.args.get("q", "").strip()
    sort_by = request.args.get("sort", "default")

    selected_categories = request.args.getlist("category")
    selected_availability = request.args.getlist("availability")

    # =========================================
    # DYNAMIC PRICE RANGE
    # =========================================

    db_max_price = db.session.query(
        func.max(Product.price)
    ).scalar()

    slider_max = (
        math.ceil(float(db_max_price) / 50) * 50
        if db_max_price else 5000
    )

    raw_max_price = request.args.get("max_price", type=int)
    if raw_max_price is None or raw_max_price < 0:
        max_price = slider_max
    else:
        max_price = min(raw_max_price, slider_max)

    # =========================================
    # BUILD PRODUCT QUERY
    # =========================================

    query = Product.query.join(Category)

    # Search products and categories

    if search:

        pattern = f"%{search}%"

        query = query.filter(
            or_(
                Product.name.ilike(pattern),
                Category.name.ilike(pattern),
            )
        )

    # Filter by category

    if selected_categories:

        query = query.filter(
            Category.name.in_(selected_categories)
        )

    # Filter by availability

    if len(selected_availability) == 1:

        if selected_availability[0] == "in-stock":

            query = query.filter(
                Product.stock > 0
            )

        elif selected_availability[0] == "out-of-stock":

            query = query.filter(
                Product.stock == 0
            )

    # Filter by maximum price

    if max_price is not None:

        query = query.filter(
            Product.price <= max_price
        )

    # =========================================
    # SORT PRODUCTS
    # =========================================

    if sort_by == "low":

        query = query.order_by(
            Product.price.asc()
        )

    elif sort_by == "high":

        query = query.order_by(
            Product.price.desc()
        )

    elif sort_by == "name":

        query = query.order_by(
            Product.name.asc()
        )

    else:

        query = query.order_by(
            Product.id.desc()
        )

    # =========================================
    # RETRIEVE PRODUCTS AND CATEGORIES
    # =========================================

    products = query.all()

    categories = Category.query.order_by(
        Category.name.asc()
    ).all()

    # =========================================
    # RENDER HOMEPAGE
    # =========================================

    return render_template(
        "index.html",
        user=user,
        products=products,
        categories=categories,
        search=search,
        sort_by=sort_by,
        selected_categories=selected_categories,
        selected_availability=selected_availability,
        max_price=max_price,
        slider_max=slider_max,
    )


@shop_bp.get("/product/<int:product_id>")
def product_detail(product_id):
    product = db.get_or_404(Product, product_id)
    user = storefront_user()
    cart_quantity = 0
    if user and not user.is_admin:
        cart_quantity = db.session.scalar(
            db.select(func.sum(CartItem.quantity)).where(
                CartItem.user_id == user.id,
                CartItem.product_id == product.id,
            )
        ) or 0

    return render_template(
        "product_detail.html",
        product=product,
        user=user,
        quantity_limit=max(0, product.stock - max(0, cart_quantity)),
    )


# Customer access and form checks
class OrderError(ValueError):
    """A message that is safe to show to the shopper or admin."""


@shop_bp.app_template_global()
def order_token():
    if "order_token" not in session:
        session["order_token"] = secrets.token_hex(32)
    return session["order_token"]


def check_order_form():
    expected = session.get("order_token")
    submitted = request.form.get("order_token", "")
    if not expected or not secrets.compare_digest(submitted.encode(), expected.encode()):
        raise OrderError("Your form has expired. Refresh the page and try again.")


def customer_required(view):
    @wraps(view)
    @token_required
    def wrapped(payload, *args, **kwargs):
        try:
            user_id = int(payload["sub"])
        except (KeyError, TypeError, ValueError):
            user_id = 0

        target = "shop.my_orders" if request.endpoint == "shop.cancel_order" else "shop.cart_page"
        try:
            query = db.select(User).where(User.id == user_id)
            if request.method == "POST":
                # Serialize writes for one customer, even when their cart is empty.
                query = query.with_for_update()
            user = db.session.scalar(query)
            if not user:
                db.session.rollback()
                flash("Please sign in again.", "danger")
                response = redirect(url_for("account.login_page"))
                response.delete_cookie("access_token")
                return response
            if user.is_admin:
                db.session.rollback()
                flash("Please use a customer account to shop.", "danger")
                return redirect(url_for("shop.homepage"))
            if request.method == "POST":
                check_order_form()
            return view(user, *args, **kwargs)
        except OrderError as exc:
            db.session.rollback()
            flash(str(exc), "danger")
        except SQLAlchemyError:
            db.session.rollback()
            current_app.logger.exception("Customer order request failed")
            flash("Unable to complete the request. Please try again.", "danger")
            if request.method == "GET":
                target = "shop.homepage"
        return redirect(url_for(target), code=303)
    return wrapped


def positive_number(name, message):
    value = request.form.get(name, type=int)
    if value is None or not 1 <= value <= 2_147_483_647:
        raise OrderError(message)
    return value


@shop_bp.post("/cart")
@customer_required
def change_cart(user):
    action = request.form.get("action")
    if action not in {"add", "update", "remove"}:
        raise OrderError("Invalid cart action.")

    product_id = positive_number("product_id", "Invalid product.")
    items = db.session.scalars(
        db.select(CartItem)
        .where(CartItem.user_id == user.id, CartItem.product_id == product_id)
        .order_by(CartItem.id)
        .with_for_update()
    ).all()
    if not items and action != "add":
        raise OrderError("This item is no longer in your cart.")

    if action == "remove":
        for item in items:
            db.session.delete(item)
        message = "Item removed."
    else:
        product = db.session.scalar(
            db.select(Product).where(Product.id == product_id).with_for_update()
        )
        if product is None:
            raise OrderError("Product not found.")
        if action == "add" and "quantity" not in request.form:
            quantity = 1
        else:
            quantity = positive_number("quantity", "Enter a positive whole number.")
        if action == "add":
            quantity += sum(item.quantity for item in items)
        if quantity < 1 or quantity > product.stock:
            raise OrderError(f"Only {max(0, product.stock)} available for {product.name}.")

        if items:
            items[0].quantity = quantity
            for extra in items[1:]:
                db.session.delete(extra)
        else:
            db.session.add(CartItem(user_id=user.id, product_id=product_id, quantity=quantity))
        message = "Added to your cart." if action == "add" else "Quantity updated."

    db.session.commit()
    flash(message, "success")
    return redirect(url_for("shop.cart_page"), code=303)


def address_text(address):
    fields = (
        address.recipient_name, address.phone, address.street_address,
        address.city, address.province, address.postal_code,
    )
    if not all(value and value.strip() for value in fields):
        return ""
    return ", ".join(value.strip() for value in fields)


def cart_review(user_id, lock=False):
    customer_cart = CartItem.user_id == user_id
    cart_order = (CartItem.product_id, CartItem.id)
    address_query = (
        db.select(Address).where(Address.user_id == user_id)
        .order_by(Address.is_default.desc(), Address.id)
    )
    if lock:
        # PostgreSQL cannot lock the product side of a left join.
        items = db.session.scalars(
            db.select(CartItem).where(customer_cart).order_by(*cart_order).with_for_update()
        ).all()
        products_query = (
            db.select(Product)
            .where(Product.id.in_({item.product_id for item in items}))
            .order_by(Product.id)
            .with_for_update()
        )
        products = db.session.scalars(products_query).all() if items else []
        products_by_id = {product.id: product for product in products}
        rows = [(item, products_by_id.get(item.product_id)) for item in items]
        address_query = address_query.with_for_update()
    else:
        rows = db.session.execute(
            db.select(CartItem, Product)
            .outerjoin(Product, CartItem.product_id == Product.id)
            .where(customer_cart)
            .order_by(*cart_order)
        ).all()

    addresses = db.session.scalars(address_query).all()
    lines = {}
    for item, product in rows:
        line = lines.setdefault(item.product_id, {
            "id": item.product_id, "product": product, "quantity": 0, "items": []
        })
        line["quantity"] += item.quantity
        line["items"].append(item)

    total = Decimal("0.00")
    for line in lines.values():
        product, qty = line["product"], line["quantity"]
        line["valid"] = bool(
            product and product.price >= 0 and qty <= product.stock
            and all(item.quantity > 0 for item in line["items"])
        )
        line["subtotal"] = product.price * qty if product else Decimal("0.00")
        total += line["subtotal"]

    # A stale tab must not submit a different basket, price or saved address.
    snapshot = (
        user_id,
        [(i.id, i.product_id, i.quantity, p.name if p else None,
          str(p.price) if p else None) for i, p in rows],
        [(a.id, address_text(a)) for a in addresses],
    )
    return {
        "lines": list(lines.values()), "total": total,
        "addresses": addresses, "review": sha256(repr(snapshot).encode()).hexdigest(),
        "can_order": bool(lines and addresses) and all(x["valid"] for x in lines.values()),
    }


@shop_bp.get("/cart")
@customer_required
def cart_page(user):
    return render_template("customer/cart.html", user=user, **cart_review(user.id))

@shop_bp.post("/checkout")
@customer_required
def checkout(user):
    if request.form.getlist("payment_method") != ["COD"]:
        raise OrderError("Only Cash on Delivery (COD) is accepted.")
    if "order_status" in request.form or "payment_status" in request.form:
        raise OrderError("Invalid status. The store sets order and payment status.")

    cart = cart_review(user.id, lock=True)
    if not cart["lines"]:
        raise OrderError("Your cart is empty.")

    address_id = positive_number("address_id", "Choose a delivery address.")
    address = next((a for a in cart["addresses"] if a.id == address_id), None)
    if address is None or not address_text(address):
        raise OrderError("Choose a valid delivery address from your profile.")
    if not cart["can_order"]:
        raise OrderError("An item is unavailable. Check the quantities in your cart.")
    if request.form.get("review") != cart["review"]:
        raise OrderError("Your cart, prices or addresses changed. Review them and try again.")
    if not Decimal("0.00") <= cart["total"] <= Decimal("99999999.99"):
        raise OrderError("This order exceeds the supported total. Reduce the quantity.")

    order = Order(
        user_id=user.id, shipping_address=address_text(address),
        total_amount=cart["total"], order_status=OrderStatus.PENDING,
        payment_status=PaymentStatus.PENDING_COLLECTION,
    )
    for line in cart["lines"]:
        product, qty = line["product"], line["quantity"]
        changed = db.session.execute(
            update(Product)
            .where(Product.id == product.id, Product.stock >= qty)
            .values(stock=Product.stock - qty)
            .execution_options(synchronize_session=False)
        )
        if changed.rowcount != 1:
            raise OrderError(f"Insufficient stock for {product.name}.")
        order.items.append(OrderItem(
            product_id=product.id, quantity=qty, price_at_purchase=product.price
        ))
        for item in line["items"]:
            db.session.delete(item)

    db.session.add(order)
    db.session.flush()
    order_id = order.id
    # One commit covers the order, items, stock and cart removal.
    db.session.commit()
    flash(f"Order #{order_id} placed. Pay on delivery.", "success")
    return redirect(url_for("shop.my_orders", _anchor=f"order-{order_id}"), code=303)

# Each key lists the states from which this action is allowed.
CUSTOMER_CAN_CANCEL = (OrderStatus.PENDING, OrderStatus.CONFIRMED)
ALLOWED_FROM = {
    OrderStatus.CONFIRMED: (OrderStatus.PENDING,),
    OrderStatus.SHIPPED: (OrderStatus.CONFIRMED,),
    OrderStatus.DELIVERED: (OrderStatus.SHIPPED,),
    OrderStatus.CANCELLED: (*CUSTOMER_CAN_CANCEL, OrderStatus.SHIPPED),
}


def change_order_status(order_id, target, *, customer_id):
    # Only the @admin_required route passes customer_id=None.
    allowed = ALLOWED_FROM.get(target)
    if not allowed:
        raise OrderError("Invalid order status.")
    conditions = [Order.id == order_id, Order.payment_status == PaymentStatus.PENDING_COLLECTION]
    if customer_id is not None:
        if target != OrderStatus.CANCELLED:
            raise OrderError("Customers can only cancel orders.")
        conditions.append(Order.user_id == customer_id)
        allowed = CUSTOMER_CAN_CANCEL

    payment = {
        OrderStatus.CANCELLED: PaymentStatus.CANCELLED,
        OrderStatus.DELIVERED: PaymentStatus.COLLECTED,
    }.get(target, PaymentStatus.PENDING_COLLECTION)

    # Only one request can change a qualifying row. A second cancellation
    # matches zero rows and cannot reach the stock increments.
    changed = db.session.execute(
        update(Order)
        .where(*conditions, Order.order_status.in_(allowed))
        .values(order_status=target, payment_status=payment)
        .execution_options(synchronize_session=False)
    )
    if changed.rowcount == 0:
        raise OrderError("Order not found or this status change is no longer allowed.")

    if target == OrderStatus.CANCELLED:
        items = db.session.scalars(
            db.select(OrderItem).where(OrderItem.order_id == order_id)
            .order_by(OrderItem.product_id).with_for_update()
        ).all()
        if not items or any(item.quantity <= 0 for item in items):
            raise OrderError("Cannot restore stock for an incomplete order.")
        for item in items:
            restored = db.session.execute(
                update(Product).where(Product.id == item.product_id)
                .values(stock=Product.stock + item.quantity)
                .execution_options(synchronize_session=False)
            )
            if restored.rowcount != 1:
                raise OrderError("A product could not be restored. No changes were saved.")


@shop_bp.get("/orders")
@customer_required
def my_orders(user):

    search = request.args.get("q", "").strip()
    selected_status = request.args.get("status", "")
    selected_payment = request.args.get("payment", "")

    query = (
        db.select(Order)
        .where(Order.user_id == user.id)
        .options(
            selectinload(Order.items).selectinload(OrderItem.product)
        )
    )

    if search:
        order_number = search.lstrip("#").strip()

        conditions = [
            Order.items.any(
                OrderItem.product.has(
                    Product.name.ilike(f"%{search}%")
                )
            )
        ]

        if (
            order_number.isascii()
            and order_number.isdigit()
            and len(order_number) <= 10
        ):
            conditions.append(Order.id == int(order_number))

        query = query.where(or_(*conditions))

    if selected_status in OrderStatus.__members__:
        query = query.where(
            Order.order_status == OrderStatus[selected_status]
        )
    else:
        selected_status = ""

    if selected_payment in PaymentStatus.__members__:
        query = query.where(
            Order.payment_status == PaymentStatus[selected_payment]
        )
    else:
        selected_payment = ""

    query = query.order_by(
        Order.created_at.desc(),
        Order.id.desc()
    )

    page = request.args.get("page", 1, type=int)

    if not 1 <= page <= 2_147_483_647:
        page = 1

    pagination = db.paginate(
        query,
        page=page,
        per_page=10,
        error_out=False
    )

    return render_template(
        "customer/my_orders.html",
        user=user,
        pagination=pagination,
        search=search,
        selected_status=selected_status,
        selected_payment=selected_payment,
        steps=(
            OrderStatus.PENDING,
            OrderStatus.CONFIRMED,
            OrderStatus.SHIPPED,
            OrderStatus.DELIVERED
        ),
        cancellable=CUSTOMER_CAN_CANCEL
    )


@shop_bp.post("/orders/<int:order_id>/cancel")
@customer_required
def cancel_order(user, order_id):
    if "order_status" in request.form or "payment_status" in request.form:
        raise OrderError("Invalid status. Use the cancellation button.")
    change_order_status(order_id, OrderStatus.CANCELLED, customer_id=user.id)
    db.session.commit()
    flash(f"Order #{order_id} cancelled. No payment is due.", "success")
    return redirect(url_for("shop.my_orders"), code=303)
