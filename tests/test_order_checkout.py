"""UC-08: Đặt hàng và nhập thông tin giao hàng.

Hàm kiểm thử chính: order_service.validate_checkout_info, order_service.create_order.
Kỹ thuật: Path Testing (các đường đi trong create_order), Exception Testing + kiểm tra rollback giao dịch.
"""
import sqlite3

import pytest

from app.exceptions import InsufficientStockError, NotFoundError, ValidationError
from app.repositories import book_repository, order_repository
from app.services import order_service
from app.utils import validators
from conftest import get_cart, set_cart

INFO = ("Nguyễn Văn An", "0912345678", "12 Phố Huế, Hà Nội")


def count(db, table):
    return db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def stock(db, book):
    return book_repository.get_by_id(db, book.id).stock


# ---------------------------------------------------------------- validator: Condition Coverage
@pytest.mark.parametrize(
    "phone, expected",
    [("0912345678", True), ("+84912345678", True), ("091 234 5678", True), ("091234567", False), ("09123456789", False), ("1912345678", False), ("09123abc78", False), ("", False), (None, False)],
)
def test_validate_phone(phone, expected):
    assert validators.validate_phone(phone) is expected


@pytest.mark.parametrize("name, expected", [("An", True), ("A", False), ("  ", False), ("x" * 100, True), ("x" * 101, False), (None, False)])
def test_validate_receiver_name(name, expected):
    assert validators.validate_receiver_name(name) is expected


def test_validate_checkout_info_normalizes_values():
    info = order_service.validate_checkout_info("  An Nguyễn ", "091 234 5678", "  12 Phố Huế  ")
    assert info == {"receiver_name": "An Nguyễn", "phone": "0912345678", "address": "12 Phố Huế"}


def test_validate_checkout_info_reports_every_invalid_field():
    with pytest.raises(ValidationError) as exc:
        order_service.validate_checkout_info("", "abc", "")
    assert set(exc.value.errors) == {"receiver_name", "phone", "address"}


# ---------------------------------------------------------------- create_order: đường đi thành công
def test_create_order_success_persists_everything(db, make_user, make_book):
    user = make_user()
    a, b = make_book("A", price=50000, stock=10), make_book("B", price=30000, stock=5)
    order_id = order_service.create_order(db, user.id, {str(a.id): 2, str(b.id): 1}, *INFO)

    order = order_repository.get_by_id(db, order_id)
    assert order.status == "PENDING" and order.user_id == user.id
    assert order.total_amount == 130000  # 2 x 50.000 + 1 x 30.000, tính phía server
    assert (order.receiver_name, order.phone, order.address) == INFO
    items = order_repository.get_items(db, order_id)
    assert {(i.book_title, i.unit_price, i.quantity) for i in items} == {("A", 50000, 2), ("B", 30000, 1)}
    assert (stock(db, a), stock(db, b)) == (8, 4)  # đã trừ tồn kho
    assert not db.in_transaction  # đã commit


def test_create_order_snapshot_price_is_unaffected_by_later_price_change(db, make_user, make_book):
    user = make_user()
    book = make_book(price=50000)
    order_id = order_service.create_order(db, user.id, {str(book.id): 1}, *INFO)
    db.execute("UPDATE books SET price = 99999 WHERE id = ?", (book.id,))
    db.commit()
    assert order_repository.get_items(db, order_id)[0].unit_price == 50000


def test_create_order_can_buy_entire_stock(db, make_user, make_book):
    user = make_user()
    book = make_book(stock=3)
    order_service.create_order(db, user.id, {str(book.id): 3}, *INFO)
    assert stock(db, book) == 0


# ---------------------------------------------------------------- create_order: các nhánh lỗi
def test_create_order_empty_cart(db, make_user):
    user = make_user()
    with pytest.raises(ValidationError) as exc:
        order_service.create_order(db, user.id, {}, *INFO)
    assert "cart" in exc.value.errors and count(db, "orders") == 0


def test_create_order_invalid_info_does_not_touch_database(db, make_user, make_book):
    user, book = make_user(), make_book(stock=5)
    with pytest.raises(ValidationError):
        order_service.create_order(db, user.id, {str(book.id): 1}, "", "123", "")
    assert count(db, "orders") == 0 and stock(db, book) == 5


def test_create_order_insufficient_stock(db, make_user, make_book):
    user, book = make_user(), make_book(stock=2)
    with pytest.raises(InsufficientStockError):
        order_service.create_order(db, user.id, {str(book.id): 3}, *INFO)
    assert count(db, "orders") == 0 and stock(db, book) == 2


def test_create_order_out_of_stock_book(db, make_user, make_book):
    user, book = make_user(), make_book(stock=0)
    with pytest.raises(InsufficientStockError):
        order_service.create_order(db, user.id, {str(book.id): 1}, *INFO)


def test_create_order_book_no_longer_exists(db, make_user):
    with pytest.raises(NotFoundError):
        order_service.create_order(db, make_user().id, {"9999": 1}, *INFO)
    assert count(db, "orders") == 0


@pytest.mark.parametrize("bad_cart", [{"abc": 1}, {"1": 0}, {"1": -2}, {"1": "5"}, {"1": 1.5}])
def test_create_order_rejects_tampered_cart(db, make_user, make_book, bad_cart):
    make_book()
    with pytest.raises(ValidationError):
        order_service.create_order(db, make_user().id, bad_cart, *INFO)
    assert count(db, "orders") == 0


def test_create_order_rolls_back_all_lines_when_a_later_line_fails(db, make_user, make_book):
    """Path Testing: dòng 1 hợp lệ, dòng 2 thiếu hàng => KHÔNG được trừ kho dòng 1 và KHÔNG có đơn."""
    user = make_user()
    ok, short = make_book("Đủ hàng", stock=5), make_book("Thiếu hàng", stock=1)
    with pytest.raises(InsufficientStockError):
        order_service.create_order(db, user.id, {str(ok.id): 2, str(short.id): 4}, *INFO)
    assert stock(db, ok) == 5 and stock(db, short) == 1
    assert count(db, "orders") == 0 and count(db, "order_items") == 0


# ---------------------------------------------------------------- Exception Testing với mock
def test_database_error_midway_rolls_back_order_and_stock(db, make_user, make_book, monkeypatch):
    """Giả lập lỗi SQLite khi ghi chi tiết đơn: đơn đã INSERT phải bị hoàn tác."""
    user, book = make_user(), make_book(stock=5)

    def boom(*args, **kwargs):
        raise sqlite3.OperationalError("disk I/O error")

    monkeypatch.setattr(order_repository, "add_item", boom)
    with pytest.raises(sqlite3.OperationalError):
        order_service.create_order(db, user.id, {str(book.id): 2}, *INFO)
    assert count(db, "orders") == 0 and stock(db, book) == 5
    assert not db.in_transaction


def test_lost_race_on_stock_update_rolls_back(db, make_user, make_book, monkeypatch):
    """Giả lập người khác vừa mua mất hàng: decrease_stock trả False => huỷ toàn bộ đơn."""
    user, book = make_user(), make_book(stock=5)
    monkeypatch.setattr(book_repository, "decrease_stock", lambda *a, **k: False)
    with pytest.raises(InsufficientStockError):
        order_service.create_order(db, user.id, {str(book.id): 1}, *INFO)
    assert count(db, "orders") == 0 and count(db, "order_items") == 0


def test_database_check_constraint_blocks_negative_stock(db, make_book):
    book = make_book(stock=1)
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("UPDATE books SET stock = -1 WHERE id = ?", (book.id,))


def test_decrease_stock_is_conditional(db, make_book):
    book = make_book(stock=2)
    assert book_repository.decrease_stock(db, book.id, 3) is False
    assert book_repository.decrease_stock(db, book.id, 2) is True
    assert stock(db, book) == 0


# ---------------------------------------------------------------- route
def test_checkout_requires_login(client):
    response = client.get("/order/checkout")
    assert response.status_code == 302 and "/auth/login" in response.headers["Location"]


def test_checkout_with_empty_cart_redirects_to_cart(user_client):
    response = user_client.get("/order/checkout")
    assert response.status_code == 302 and response.headers["Location"].endswith("/cart")


def test_checkout_page_shows_summary(user_client, make_book):
    book = make_book("Sách đặt", price=70000)
    set_cart(user_client, {str(book.id): 2})
    html = user_client.get("/order/checkout").get_data(as_text=True)
    assert "Sách đặt" in html and "140.000" in html and 'value="Người Mua"' in html


def test_checkout_post_success(user_client, db, make_book):
    book = make_book(price=70000, stock=5)
    set_cart(user_client, {str(book.id): 2})
    data = {"receiver_name": INFO[0], "phone": INFO[1], "address": INFO[2]}
    response = user_client.post("/order/checkout", data=data)
    assert response.status_code == 302
    order = order_repository.list_all(db)[0]
    assert response.headers["Location"].endswith(f"/order/{order.id}")
    assert order.total_amount == 140000 and order.status == "PENDING"
    assert stock(db, book) == 3 and get_cart(user_client) == {}  # trừ kho và xoá giỏ


def test_checkout_post_ignores_price_and_total_sent_by_client(user_client, db, make_book):
    book = make_book(price=70000, stock=5)
    set_cart(user_client, {str(book.id): 1})
    data = {"receiver_name": INFO[0], "phone": INFO[1], "address": INFO[2], "total_amount": "1", "price": "1", "unit_price": "1"}
    user_client.post("/order/checkout", data=data)
    assert order_repository.list_all(db)[0].total_amount == 70000


def test_checkout_post_invalid_info_returns_400_and_keeps_cart(user_client, db, make_book):
    book = make_book(stock=5)
    set_cart(user_client, {str(book.id): 1})
    response = user_client.post("/order/checkout", data={"receiver_name": "A", "phone": "12", "address": ""})
    assert response.status_code == 400
    assert count(db, "orders") == 0 and get_cart(user_client) == {str(book.id): 1}


def test_checkout_post_stock_changed_after_adding_to_cart(user_client, db, make_book):
    book = make_book(stock=5)
    set_cart(user_client, {str(book.id): 4})
    db.execute("UPDATE books SET stock = 1 WHERE id = ?", (book.id,))
    db.commit()
    response = user_client.post("/order/checkout", data={"receiver_name": INFO[0], "phone": INFO[1], "address": INFO[2]})
    assert response.status_code == 302 and response.headers["Location"].endswith("/cart")
    assert count(db, "orders") == 0 and stock(db, book) == 1


def test_create_order_works_when_caller_already_opened_a_transaction(db, make_user, make_book):
    """Nhánh `db.in_transaction` đúng: không mở BEGIN lần hai (SQLite sẽ báo lỗi nếu lồng giao dịch)."""
    user, book = make_user(), make_book(stock=4)
    db.execute("BEGIN")
    order_id = order_service.create_order(db, user.id, {str(book.id): 1}, *INFO)
    assert order_repository.get_by_id(db, order_id).status == "PENDING" and stock(db, book) == 3
