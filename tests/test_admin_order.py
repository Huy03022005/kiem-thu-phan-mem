"""UC-13: Quản lý đơn hàng (xem, lọc, đổi trạng thái, xoá, phân quyền).

Hàm kiểm thử chính: admin_service.update_order_status, delete_order, list_orders.
Kỹ thuật: Path Testing toàn bộ bảng chuyển trạng thái (16 cặp), Exception Testing (rollback).
"""
import itertools
import sqlite3

import pytest

from app.exceptions import ConflictError, NotFoundError, ValidationError
from app.models.order import ALLOWED_TRANSITIONS, ORDER_STATUSES
from app.repositories import book_repository, order_repository
from app.services import admin_service
from app.utils import validators


def stock(db, book):
    return book_repository.get_by_id(db, book.id).stock


@pytest.fixture
def order_of(make_user, make_book, make_order):
    """Tạo đơn một cuốn ở trạng thái tuỳ ý; trả về (order, book)."""

    def _make(status="PENDING", qty=2, book_stock=10):
        book = make_book(stock=book_stock)
        return make_order(make_user(f"u{status.lower()}{qty}{book.id}"), [(book, qty)], status), book

    return _make


@pytest.mark.parametrize("status, expected", [("PENDING", True), ("SHIPPING", True), ("COMPLETED", True), ("CANCELLED", True), ("pending", False), ("DONE", False), ("", False), (None, False)])
def test_validate_order_status(status, expected):
    assert validators.validate_order_status(status) is expected


# ---------------------------------------------------------------- Path Testing: mọi cặp (từ, đến)
@pytest.mark.parametrize("old, new", list(itertools.product(ORDER_STATUSES, ORDER_STATUSES)))
def test_status_transition_matrix(db, order_of, old, new):
    order, _ = order_of(old)
    if new in ALLOWED_TRANSITIONS[old]:
        assert admin_service.update_order_status(db, order.id, new).status == new
    else:
        with pytest.raises(ConflictError):
            admin_service.update_order_status(db, order.id, new)
        assert order_repository.get_by_id(db, order.id).status == old  # trạng thái không đổi


def test_update_status_accepts_lowercase_input(db, order_of):
    order, _ = order_of("PENDING")
    assert admin_service.update_order_status(db, order.id, " shipping ").status == "SHIPPING"


@pytest.mark.parametrize("bad", ["", "DONE", None, "SHIPPING; DROP TABLE orders"])
def test_update_status_invalid_value(db, order_of, bad):
    order, _ = order_of("PENDING")
    with pytest.raises(ValidationError):
        admin_service.update_order_status(db, order.id, bad)
    assert order_repository.get_by_id(db, order.id).status == "PENDING"


def test_update_status_order_not_found(db):
    with pytest.raises(NotFoundError):
        admin_service.update_order_status(db, 9999, "SHIPPING")


def test_cancelling_restores_stock(db, order_of):
    order, book = order_of("PENDING", qty=3, book_stock=7)
    admin_service.update_order_status(db, order.id, "CANCELLED")
    assert stock(db, book) == 10


def test_non_cancel_transition_does_not_change_stock(db, order_of):
    order, book = order_of("PENDING", qty=3, book_stock=7)
    admin_service.update_order_status(db, order.id, "SHIPPING")
    assert stock(db, book) == 7


def test_cancelling_skips_books_that_were_deleted(db, order_of):
    order, book = order_of("PENDING")
    db.execute("DELETE FROM books WHERE id = ?", (book.id,))
    db.commit()
    assert admin_service.update_order_status(db, order.id, "CANCELLED").status == "CANCELLED"


def test_status_update_failure_rolls_back_restock(db, order_of, monkeypatch):
    """Exception Testing: lỗi khi ghi trạng thái => số lượng sách đã hoàn kho cũng phải hoàn tác."""
    order, book = order_of("PENDING", qty=3, book_stock=7)

    def boom(*a, **k):
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(order_repository, "update_status", boom)
    with pytest.raises(sqlite3.OperationalError):
        admin_service.update_order_status(db, order.id, "CANCELLED")
    assert stock(db, book) == 7 and order_repository.get_by_id(db, order.id).status == "PENDING"


# ---------------------------------------------------------------- xoá đơn
@pytest.mark.parametrize("status, restocked", [("PENDING", True), ("SHIPPING", True), ("COMPLETED", False), ("CANCELLED", False)])
def test_delete_order_restock_rule_by_status(db, order_of, status, restocked):
    order, book = order_of(status, qty=2, book_stock=5)
    admin_service.delete_order(db, order.id)
    assert order_repository.get_by_id(db, order.id) is None
    assert stock(db, book) == (7 if restocked else 5)
    assert db.execute("SELECT COUNT(*) FROM order_items WHERE order_id = ?", (order.id,)).fetchone()[0] == 0  # xoá cả chi tiết


def test_delete_order_not_found(db):
    with pytest.raises(NotFoundError):
        admin_service.delete_order(db, 9999)


# ---------------------------------------------------------------- danh sách và chi tiết
def test_list_orders_all_filter_and_unknown_filter(db, order_of):
    order_of("PENDING")
    order_of("COMPLETED")
    assert admin_service.list_orders(db)["pagination"]["total"] == 2
    assert {o.status for o in admin_service.list_orders(db, status="completed")["orders"]} == {"COMPLETED"}
    assert admin_service.list_orders(db, status="LẠ")["pagination"]["total"] == 2  # trạng thái lạ bị bỏ qua


def test_list_orders_includes_customer_name_and_paginates(db, make_user, make_book, make_order):
    user, book = make_user("an", full_name="Nguyễn An"), make_book()
    for _ in range(3):
        make_order(user, [(book, 1)])
    data = admin_service.list_orders(db, page=2, per_page=2)
    assert len(data["orders"]) == 1 and data["orders"][0].customer_name == "Nguyễn An"


def test_get_order_detail(db, order_of):
    order, _ = order_of("PENDING")
    assert len(admin_service.get_order_detail(db, order.id).items) == 1
    with pytest.raises(NotFoundError):
        admin_service.get_order_detail(db, 9999)


# ---------------------------------------------------------------- route + phân quyền
def test_user_cannot_access_admin_order_features(user_client, order_of):
    order, _ = order_of("PENDING")
    assert user_client.get("/admin/orders").status_code == 403
    assert user_client.get(f"/admin/orders/{order.id}").status_code == 403
    assert user_client.post("/admin/orders/update-status", data={"order_id": order.id, "status": "SHIPPING"}).status_code == 403
    assert user_client.post(f"/admin/orders/delete/{order.id}").status_code == 403


def test_guest_is_redirected_from_admin_orders(client):
    assert client.get("/admin/orders").status_code == 302


def test_admin_order_list_and_detail_pages(admin_client, order_of):
    order, book = order_of("PENDING")
    assert f"#{order.id}" in admin_client.get("/admin/orders").get_data(as_text=True)
    assert "Chờ xử lý" in admin_client.get(f"/admin/orders/{order.id}").get_data(as_text=True)
    assert admin_client.get("/admin/orders/9999").status_code == 404


def test_admin_updates_status_via_post(admin_client, db, order_of):
    order, _ = order_of("PENDING")
    response = admin_client.post("/admin/orders/update-status", data={"order_id": order.id, "status": "SHIPPING"})
    assert response.status_code == 302 and order_repository.get_by_id(db, order.id).status == "SHIPPING"


def test_admin_update_status_from_detail_page_redirects_back(admin_client, order_of):
    order, _ = order_of("PENDING")
    response = admin_client.post("/admin/orders/update-status", data={"order_id": order.id, "status": "SHIPPING", "from": "detail"})
    assert response.headers["Location"].endswith(f"/admin/orders/{order.id}")


def test_admin_update_status_invalid_does_not_change(admin_client, db, order_of):
    order, _ = order_of("PENDING")
    html = admin_client.post("/admin/orders/update-status", data={"order_id": order.id, "status": "HACK"}, follow_redirects=True).get_data(as_text=True)
    assert "không hợp lệ" in html and order_repository.get_by_id(db, order.id).status == "PENDING"


def test_admin_update_status_with_garbage_order_id(admin_client):
    assert admin_client.post("/admin/orders/update-status", data={"order_id": "abc", "status": "SHIPPING"}).status_code == 302


def test_admin_deletes_order_via_post_only(admin_client, db, order_of):
    order, _ = order_of("PENDING")
    assert admin_client.get(f"/admin/orders/delete/{order.id}").status_code == 405
    assert admin_client.get("/admin/orders/update-status").status_code == 405
    admin_client.post(f"/admin/orders/delete/{order.id}")
    assert order_repository.get_by_id(db, order.id) is None


def test_admin_order_list_filter_by_status_query(admin_client, order_of):
    pending, _ = order_of("PENDING")
    done, _ = order_of("COMPLETED")
    html = admin_client.get("/admin/orders?status=COMPLETED").get_data(as_text=True)
    assert f"#{done.id}</a>" in html and f"#{pending.id}</a>" not in html
