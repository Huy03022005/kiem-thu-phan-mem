"""Route xác thực: /auth/register, /auth/login, /auth/logout (UC-01, UC-02, UC-03).

Route chỉ đọc request, gọi service và trả về response; không chứa logic nghiệp vụ.
"""
from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for

from app.db import get_db
from app.exceptions import AppError
from app.services import auth_service
from app.utils.helpers import is_safe_redirect_target

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if g.current_user is not None:
        return redirect(url_for("books.index"))
    if request.method == "GET":
        return render_template("auth/register.html", errors={}, form={})

    form = request.form
    try:
        auth_service.register_user(
            get_db(),
            form.get("username"),
            form.get("email"),
            form.get("password"),
            form.get("confirm_password"),
            full_name=form.get("full_name", ""),
            requested_role=form.get("role"),  # nếu client cố gửi role, service sẽ từ chối
        )
    except AppError as error:
        flash(error.message, "danger")
        # Không đưa lại mật khẩu vào form.
        safe_form = {k: form.get(k, "") for k in ("username", "email", "full_name")}
        return render_template("auth/register.html", errors=error.errors, form=safe_form), error.status_code
    flash("Đăng ký thành công! Hãy đăng nhập.", "success")
    return redirect(url_for("auth.login"))


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    next_url = request.values.get("next", "")
    if g.current_user is not None:
        return redirect(url_for("books.index"))
    if request.method == "GET":
        return render_template("auth/login.html", next_url=next_url, username="")

    username = request.form.get("username", "")
    try:
        user = auth_service.authenticate(get_db(), username, request.form.get("password"))
    except AppError as error:
        flash(error.message, "danger")
        return render_template("auth/login.html", next_url=next_url, username=username), error.status_code

    # Đăng nhập thành công: tạo mã phiên mới, làm sạch session cũ nhưng giữ lại giỏ hàng của Guest.
    guest_cart = session.get("cart")
    token = auth_service.issue_session_token(get_db(), user.id)
    session.clear()
    session["user_id"] = user.id
    session["token"] = token
    if guest_cart:
        session["cart"] = guest_cart
    flash(f"Xin chào {user.display_name}!", "success")

    # Chuyển hướng theo vai trò: ADMIN vào dashboard, USER về trang đích (nếu an toàn) hoặc trang chủ.
    if user.is_admin:
        return redirect(url_for("admin.dashboard"))
    if is_safe_redirect_target(next_url):
        return redirect(next_url)
    return redirect(url_for("books.index"))


@auth_bp.route("/logout", methods=["GET", "POST"])
def logout():
    if g.current_user is not None:
        # Hủy mã phiên trong DB: cookie cũ không dùng lại được dù kẻ khác giữ bản sao.
        auth_service.revoke_session(get_db(), g.current_user.id)
    session.clear()
    flash("Bạn đã đăng xuất.", "info")
    return redirect(url_for("books.index"))
