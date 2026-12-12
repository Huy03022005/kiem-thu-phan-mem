"""Route đơn hàng: /order/checkout, /order/history, /order/<id> (UC-08, UC-09).

Chỉ người dùng đã đăng nhập mới được đặt hàng và xem lịch sử.
"""
from flask import Blueprint, current_app, flash, g, redirect, render_template, request, session, url_for

from app.db import get_db
from app.exceptions import AppError, InsufficientStockError, ValidationError
from app.services import cart_service, order_service
from app.utils.decorators import login_required
from app.utils.helpers import parse_int

orders_bp = Blueprint("orders", __name__, url_prefix="/order")


def _cart():
    cart = session.get("cart")
    return dict(cart) if isinstance(cart, dict) else {}


@orders_bp.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    cart = _cart()
    details = cart_service.get_cart_details(get_db(), cart)
    # Giỏ rỗng thì không có gì để đặt: quay về trang giỏ hàng.
    if details["is_empty"]:
        flash("Giỏ hàng đang trống, hãy chọn sách trước khi đặt hàng.", "warning")
        return redirect(url_for("cart.view"))

    if request.method == "GET":
        form = {"receiver_name": g.current_user.full_name, "phone": "", "address": ""}
        return render_template("orders/checkout.html", errors={}, form=form, **details)

    form = {k: request.form.get(k, "") for k in ("receiver_name", "phone", "address")}
    try:
        order_id = order_service.create_order(
            get_db(), g.current_user.id, cart, form["receiver_name"], form["phone"], form["address"]
        )
    except ValidationError as error:
        flash(error.message, "danger")
        return render_template("orders/checkout.html", errors=error.errors, form=form, **details), 400
    except InsufficientStockError as error:
        flash(error.message, "danger")
        return redirect(url_for("cart.view"))
    except AppError as error:
        flash(error.message, "danger")
        return redirect(url_for("cart.view"))

    session.pop("cart", None)  # đặt hàng thành công => xóa giỏ
    flash("Đặt hàng thành công! Đơn của bạn đang chờ xử lý.", "success")
    return redirect(url_for("orders.detail", order_id=order_id))


@orders_bp.route("/history")
@login_required
def history():
    data = order_service.get_user_orders(
        get_db(), g.current_user.id, page=parse_int(request.args.get("page"), 1),
        per_page=current_app.config["ADMIN_PER_PAGE"],
    )
    return render_template("orders/history.html", **data)


@orders_bp.route("/<int:order_id>")
@login_required
def detail(order_id):
    order = order_service.get_order_detail_for_user(get_db(), order_id, g.current_user)
    return render_template("orders/detail.html", order=order)
