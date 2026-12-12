"""Route duyệt sách: /, /category/<id>, /search, /book/<id> (UC-04, UC-05, UC-06)."""
from flask import Blueprint, current_app, render_template, request

from app.db import get_db
from app.services import book_service
from app.utils.helpers import parse_int

books_bp = Blueprint("books", __name__)


def _page():
    """Số trang từ query string; giá trị sai về trang 1."""
    return parse_int(request.args.get("page"), 1)


@books_bp.route("/")
def index():
    data = book_service.get_catalog_page(
        get_db(), page=_page(), per_page=current_app.config["BOOKS_PER_PAGE"]
    )
    return render_template("home.html", **data)


@books_bp.route("/category/<int:category_id>")
def category(category_id):
    # NotFoundError (danh mục không tồn tại) được error handler toàn cục đổi thành trang 404.
    data = book_service.get_catalog_page(
        get_db(), category_id=category_id, page=_page(), per_page=current_app.config["BOOKS_PER_PAGE"]
    )
    return render_template("books/list.html", mode="category", **data)


@books_bp.route("/search")
def search():
    data = book_service.search_books(
        get_db(), request.args.get("keyword", ""), page=_page(), per_page=current_app.config["BOOKS_PER_PAGE"]
    )
    return render_template("books/list.html", mode="search", category=None, **data)


@books_bp.route("/book/<int:book_id>")
def detail(book_id):
    data = book_service.get_book_detail(get_db(), book_id)
    return render_template("books/detail.html", **data)
