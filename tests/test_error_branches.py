"""Các nhánh xử lý lỗi ở tầng route/service mà các file test theo Use Case chưa chạm tới.

Mỗi test kiểm tra HÀNH VI thật (thông báo cho người dùng, trạng thái database sau lỗi), không chỉ gọi cho đủ dòng.
"""
import sqlite3

import pytest

from app.db import _py_lower
from app.repositories import book_repository, category_repository, order_repository
from app.services import admin_service
from conftest import set_cart


def test_py_lower_handles_none_and_text():
    assert _py_lower(None) is None and _py_lower("ĐẮC") == "đắc"


def test_book_in_stock_and_order_item_from_row_none():
    from app.models.book import Book
    from app.models.order_item import OrderItem

    assert Book(1, "t", "a", 1, 2).in_stock and not Book(1, "t", "a", 1, 0).in_stock
    assert OrderItem.from_row(None) is None


# ---------------------------------------------------------------- admin route: lỗi nghiệp vụ hiển thị cho người dùng
def test_admin_update_category_conflict_shows_message(admin_client, db, make_category):
    make_category("A")
    b = make_category("B")
    html = admin_client.post(f"/admin/categories/update/{b.id}", data={"name": "a"}, follow_redirects=True).get_data(as_text=True)
    assert "đã tồn tại" in html and category_repository.get_by_id(db, b.id).name == "B"


def test_admin_delete_category_in_use_shows_message(admin_client, db, make_category, make_book):
    cat = make_category("Có sách")
    make_book(category=cat)
    html = admin_client.post(f"/admin/categories/delete/{cat.id}", follow_redirects=True).get_data(as_text=True)
    assert "đang có 1 cuốn sách" in html and category_repository.get_by_id(db, cat.id) is not None


def test_admin_delete_unknown_book_and_order_show_message(admin_client):
    assert "Không tìm thấy sách" in admin_client.post("/admin/books/delete/999", follow_redirects=True).get_data(as_text=True)
    assert "Không tìm thấy đơn hàng" in admin_client.post("/admin/orders/delete/999", follow_redirects=True).get_data(as_text=True)


def test_admin_edit_book_with_invalid_data_returns_400_and_keeps_old_values(admin_client, db, make_book):
    book = make_book("Tên giữ nguyên", price=5000)
    form = {"title": "", "author": "A", "price": "-1", "stock": "1", "description": "", "category_id": str(book.category_id)}
    response = admin_client.post(f"/admin/books/edit/{book.id}", data=form, content_type="multipart/form-data")
    assert response.status_code == 400
    assert (book_repository.get_by_id(db, book.id).title, book_repository.get_by_id(db, book.id).price) == ("Tên giữ nguyên", 5000)


def test_guest_post_to_admin_redirects_to_login_without_next(client):
    response = client.post("/admin/categories/create", data={"name": "X"})
    assert response.status_code == 302 and response.headers["Location"].endswith("/auth/login")


# ---------------------------------------------------------------- cart / checkout route
def test_remove_missing_item_via_route_shows_message(client):
    html = client.post("/cart/remove", data={"book_id": 1}, follow_redirects=True).get_data(as_text=True)
    assert "chưa có trong giỏ hàng" in html


def test_checkout_when_book_was_deleted_after_adding_to_cart(user_client, db, make_book):
    book = make_book()
    other = make_book("Còn lại")
    set_cart(user_client, {str(book.id): 1, str(other.id): 1})
    # Giả lập sách bị xoá giữa lúc xem giỏ và lúc bấm đặt hàng: chỉ xoá trong DB, giỏ trong session vẫn còn id cũ.
    db.execute("DELETE FROM books WHERE id = ?", (book.id,))
    db.commit()
    form = {"receiver_name": "Nguyễn An", "phone": "0912345678", "address": "12 Phố Huế"}
    # Trang checkout bỏ qua dòng đã xoá nhưng create_order duyệt cả giỏ session => phải từ chối toàn bộ đơn.
    response = user_client.post("/order/checkout", data=form, follow_redirects=True)
    assert "không còn tồn tại" in response.get_data(as_text=True)
    assert order_repository.count_all(db) == 0
    assert book_repository.get_by_id(db, other.id).stock == 10  # không bị trừ kho


# ---------------------------------------------------------------- service: nhánh ngoại lệ
def test_create_category_integrity_error_is_reported_as_conflict(db, make_category, monkeypatch):
    # Dùng tên ASCII: ràng buộc UNIQUE COLLATE NOCASE của SQLite chỉ gộp hoa/thường với ký tự ASCII
    # (chữ Đ/đ do service kiểm tra bằng py_lower), nên đây là trường hợp chốt chặn cuối ở database.
    make_category("Sach")
    monkeypatch.setattr(category_repository, "get_by_name", lambda *a, **k: None)  # bỏ qua kiểm tra trước
    from app.exceptions import ConflictError

    with pytest.raises(ConflictError):
        admin_service.create_category(db, "sach")
    assert not db.in_transaction


def test_delete_order_failure_rolls_back_restock(db, make_user, make_book, make_order, monkeypatch):
    book = make_book(stock=5)
    order = make_order(make_user(), [(book, 2)], "PENDING")

    def boom(*a, **k):
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(order_repository, "delete", boom)
    with pytest.raises(sqlite3.OperationalError):
        admin_service.delete_order(db, order.id)
    assert book_repository.get_by_id(db, book.id).stock == 5  # kho không bị cộng dôi
    assert order_repository.get_by_id(db, order.id) is not None


def test_context_processor_survives_database_failure(app, monkeypatch):
    """Trang lỗi/trang chủ vẫn dựng được dù truy vấn danh mục điều hướng bị lỗi."""
    from app import category_repository as nav_repo

    def boom(db):
        raise sqlite3.OperationalError("no such table")

    monkeypatch.setattr(nav_repo, "get_all", boom)
    response = app.test_client().get("/auth/login")
    assert response.status_code == 200 and "Chưa có danh mục" in response.get_data(as_text=True)
