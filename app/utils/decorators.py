"""Decorator phân quyền cho route.

- ``login_required``: yêu cầu đã đăng nhập (USER hoặc ADMIN).
- ``admin_required``: yêu cầu đã đăng nhập VÀ có vai trò ADMIN.
"""
from functools import wraps

from flask import abort, flash, g, redirect, request, url_for


def _redirect_to_login():
    """Chuyển tới trang đăng nhập; với request GET thì nhớ trang đích để quay lại sau khi đăng nhập."""
    flash("Vui lòng đăng nhập để tiếp tục.", "warning")
    if request.method == "GET":
        return redirect(url_for("auth.login", next=request.full_path.rstrip("?")))
    return redirect(url_for("auth.login"))


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        # Chưa đăng nhập => về trang đăng nhập.
        if g.current_user is None:
            return _redirect_to_login()
        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        # Nhánh 1: chưa đăng nhập => về trang đăng nhập.
        if g.current_user is None:
            return _redirect_to_login()
        # Nhánh 2: đã đăng nhập nhưng không phải ADMIN => 403 Forbidden.
        if not g.current_user.is_admin:
            abort(403)
        # Nhánh 3: ADMIN => cho đi tiếp.
        return view(*args, **kwargs)

    return wrapped
