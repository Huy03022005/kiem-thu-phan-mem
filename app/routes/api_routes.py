"""API JSON chỉ đọc: /api/books và /api/books/<id>.

Dùng để kiểm thử tích hợp tầng HTTP và để các client khác đọc danh mục sách.
"""
from flask import Blueprint, current_app, jsonify, request

from app.db import get_db
from app.services import book_service
from app.utils.helpers import parse_int

api_bp = Blueprint("api", __name__, url_prefix="/api")


@api_bp.route("/books")
def books():
    keyword = request.args.get("keyword", "")
    category_id = parse_int(request.args.get("category_id"))
    page = parse_int(request.args.get("page"), 1)
    per_page = current_app.config["BOOKS_PER_PAGE"]
    if keyword.strip():
        data = book_service.search_books(get_db(), keyword, page=page, per_page=per_page)
    else:
        data = book_service.get_catalog_page(get_db(), category_id=category_id, page=page, per_page=per_page)
    return jsonify(
        {"items": [b.to_dict() for b in data["books"]], "pagination": data["pagination"]}
    )


@api_bp.route("/books/<int:book_id>")
def book_detail(book_id):
    data = book_service.get_book_detail(get_db(), book_id)
    return jsonify(data["book"].to_dict())
