"""Route khu quản trị /admin/* (UC-10 đến UC-14). Mọi route đều yêu cầu ADMIN.

Thao tác thay đổi dữ liệu (tạo, sửa, xóa, đổi trạng thái) chỉ nhận POST và có CSRF token.
"""
from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    send_file,
    url_for,
)

from app.db import get_db
from app.exceptions import AppError, ValidationError
from app.models.order import ORDER_STATUSES
from app.repositories import category_repository
from app.services import admin_service, book_service, statistics_service
from app.utils.decorators import admin_required
from app.utils.helpers import parse_int, save_cover_image

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def _page():
    return parse_int(request.args.get("page"), 1)


def _per_page():
    return current_app.config["ADMIN_PER_PAGE"]


@admin_bp.route("/")
@admin_required
def index():
    return redirect(url_for("admin.dashboard"))


# ------------------------------------------------------------------ UC-14: dashboard


@admin_bp.route("/dashboard")
@admin_required
def dashboard():
    stats = statistics_service.get_dashboard_stats(get_db())
    return render_template("admin/dashboard.html", stats=stats, statuses=ORDER_STATUSES)


@admin_bp.route("/export-excel")
@admin_required
def export_excel():
    stream = statistics_service.export_orders_to_xlsx(get_db())
    return send_file(
        stream,
        as_attachment=True,
        download_name="bao_cao_don_hang.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


# ------------------------------------------------------------------ UC-10: danh mục


@admin_bp.route("/categories")
@admin_required
def categories():
    return render_template("admin/categories.html", categories=admin_service.list_categories(get_db()))


@admin_bp.route("/categories/create", methods=["POST"])
@admin_required
def category_create():
    try:
        admin_service.create_category(get_db(), request.form.get("name"), request.form.get("description", ""))
        flash("Đã thêm danh mục.", "success")
    except AppError as error:
        flash(error.message, "danger")
    return redirect(url_for("admin.categories"))


@admin_bp.route("/categories/update/<int:category_id>", methods=["POST"])
@admin_required
def category_update(category_id):
    try:
        admin_service.update_category(
            get_db(), category_id, request.form.get("name"), request.form.get("description", "")
        )
        flash("Đã cập nhật danh mục.", "success")
    except AppError as error:
        flash(error.message, "danger")
    return redirect(url_for("admin.categories"))


@admin_bp.route("/categories/delete/<int:category_id>", methods=["POST"])
@admin_required
def category_delete(category_id):
    try:
        admin_service.delete_category(get_db(), category_id)
        flash("Đã xóa danh mục.", "success")
    except AppError as error:
        flash(error.message, "danger")
    return redirect(url_for("admin.categories"))


# ------------------------------------------------------------------ UC-11: sách


@admin_bp.route("/books")
@admin_required
def books():
    data = admin_service.list_books(
        get_db(), keyword=request.args.get("q", ""), page=_page(), per_page=_per_page()
    )
    return render_template("admin/books.html", **data)


def _render_book_form(book_form, errors, book=None, status=200):
    categories = category_repository.get_all(get_db())
    return (
        render_template("admin/book_form.html", form=book_form, errors=errors, book=book, categories=categories),
        status,
    )


@admin_bp.route("/books/create", methods=["GET", "POST"])
@admin_required
def book_create():
    if request.method == "GET":
        return _render_book_form({}, {})
    form = request.form
    try:
        cover = save_cover_image(request.files.get("cover"), current_app.config["UPLOAD_FOLDER"])
        admin_service.create_book(get_db(), form, cover_filename=cover)
    except ValidationError as error:
        flash(error.message, "danger")
        return _render_book_form(form, error.errors, status=400)
    flash("Đã thêm sách mới.", "success")
    return redirect(url_for("admin.books"))


@admin_bp.route("/books/edit/<int:book_id>", methods=["GET", "POST"])
@admin_required
def book_edit(book_id):
    book = book_service.get_book_detail(get_db(), book_id)["book"]  # 404 nếu không tồn tại
    if request.method == "GET":
        form = {
            "title": book.title, "author": book.author, "price": book.price, "stock": book.stock,
            "description": book.description, "category_id": book.category_id,
        }
        return _render_book_form(form, {}, book=book)
    form = request.form
    try:
        cover = save_cover_image(request.files.get("cover"), current_app.config["UPLOAD_FOLDER"])
        admin_service.update_book(get_db(), book_id, form, cover_filename=cover)
    except ValidationError as error:
        flash(error.message, "danger")
        return _render_book_form(form, error.errors, book=book, status=400)
    flash("Đã cập nhật sách.", "success")
    return redirect(url_for("admin.books"))


@admin_bp.route("/books/delete/<int:book_id>", methods=["POST"])
@admin_required
def book_delete(book_id):
    try:
        admin_service.delete_book(get_db(), book_id)
        flash("Đã xóa sách.", "success")
    except AppError as error:
        flash(error.message, "danger")
    return redirect(url_for("admin.books"))


# ------------------------------------------------------------------ UC-12: khách hàng


@admin_bp.route("/customers")
@admin_required
def customers():
    data = admin_service.list_customers(
        get_db(), keyword=request.args.get("q", ""), page=_page(), per_page=_per_page()
    )
    return render_template("admin/customers.html", **data)


# ------------------------------------------------------------------ UC-13: đơn hàng


@admin_bp.route("/orders")
@admin_required
def orders():
    data = admin_service.list_orders(
        get_db(), status=request.args.get("status"), page=_page(), per_page=_per_page()
    )
    return render_template("admin/orders.html", statuses=ORDER_STATUSES, **data)


@admin_bp.route("/orders/<int:order_id>")
@admin_required
def order_detail(order_id):
    order = admin_service.get_order_detail(get_db(), order_id)
    return render_template("admin/order_detail.html", order=order)


@admin_bp.route("/orders/update-status", methods=["POST"])
@admin_required
def order_update_status():
    order_id = parse_int(request.form.get("order_id"))
    try:
        admin_service.update_order_status(get_db(), order_id, request.form.get("status"))
        flash("Đã cập nhật trạng thái đơn hàng.", "success")
    except AppError as error:
        flash(error.message, "danger")
    # Quay lại trang chi tiết nếu thao tác xuất phát từ đó, ngược lại về danh sách.
    if request.form.get("from") == "detail" and order_id is not None:
        return redirect(url_for("admin.order_detail", order_id=order_id))
    return redirect(url_for("admin.orders"))


@admin_bp.route("/orders/delete/<int:order_id>", methods=["POST"])
@admin_required
def order_delete(order_id):
    try:
        admin_service.delete_order(get_db(), order_id)
        flash("Đã xóa đơn hàng.", "success")
    except AppError as error:
        flash(error.message, "danger")
    return redirect(url_for("admin.orders"))
