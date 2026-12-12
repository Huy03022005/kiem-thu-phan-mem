"""Route giỏ hàng: /cart, /cart/add, /cart/update, /cart/remove (UC-07).

Giỏ hàng lưu trong session nên Guest và User đều dùng được.
"""
from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from app.db import get_db
from app.exceptions import AppError
from app.services import cart_service
from app.utils.helpers import is_safe_redirect_target, parse_int

cart_bp = Blueprint("cart", __name__, url_prefix="/cart")


def _load_cart():
    """Đọc giỏ từ session; nếu dữ liệu không phải dict (cookie lạ) thì coi như giỏ rỗng."""
    cart = session.get("cart")
    return dict(cart) if isinstance(cart, dict) else {}


def _save_cart(cart):
    session["cart"] = cart
    session.modified = True


def _back(default_endpoint="cart.view"):
    """Quay lại trang người dùng đang đứng (tham số next) nếu an toàn, ngược lại về trang đích mặc định."""
    target = request.form.get("next", "")
    if is_safe_redirect_target(target):
        return redirect(target)
    return redirect(url_for(default_endpoint))


@cart_bp.route("", methods=["GET"])
def view():
    details = cart_service.get_cart_details(get_db(), _load_cart())
    return render_template("cart/cart.html", **details)


@cart_bp.route("/add", methods=["POST"])
def add():
    try:
        cart = cart_service.add_to_cart(
            get_db(),
            _load_cart(),
            parse_int(request.form.get("book_id")),
            parse_int(request.form.get("quantity", "1")),
        )
        _save_cart(cart)
        flash("Đã thêm sách vào giỏ hàng.", "success")
    except AppError as error:
        flash(error.message, "danger")
    return _back()


@cart_bp.route("/update", methods=["POST"])
def update():
    try:
        cart = cart_service.update_cart_item(
            get_db(),
            _load_cart(),
            parse_int(request.form.get("book_id")),
            parse_int(request.form.get("quantity")),
        )
        _save_cart(cart)
        flash("Đã cập nhật số lượng.", "success")
    except AppError as error:
        flash(error.message, "danger")
    return redirect(url_for("cart.view"))


@cart_bp.route("/remove", methods=["POST"])
def remove():
    try:
        cart = cart_service.remove_from_cart(_load_cart(), parse_int(request.form.get("book_id")))
        _save_cart(cart)
        flash("Đã xóa sách khỏi giỏ hàng.", "info")
    except AppError as error:
        flash(error.message, "danger")
    return redirect(url_for("cart.view"))
