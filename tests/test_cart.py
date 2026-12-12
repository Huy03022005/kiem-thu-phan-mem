"""UC-07: Quản lý giỏ hàng.

Hàm kiểm thử chính: cart_service.add_to_cart / update_cart_item / remove_from_cart / calculate_total / get_cart_details.
Kỹ thuật: Statement + Branch Coverage cho add_to_cart (5 nhánh lỗi/thành công), Path Testing, Exception Testing.
"""
import pytest

from app.exceptions import InsufficientStockError, NotFoundError, ValidationError
from app.services import cart_service
from app.utils import validators
from conftest import get_cart, set_cart


# ---------------------------------------------------------------- validate_quantity: Condition Coverage
@pytest.mark.parametrize(
    "quantity, max_stock, expected",
    [
        (1, None, True),  # biên dưới
        (5, 5, True),  # đúng bằng tồn kho
        (6, 5, False),  # vượt tồn kho
        (0, None, False),
        (-1, None, False),
        (True, None, False),  # bool không được coi là số lượng
        ("3", None, False),  # chuỗi
        (2.0, None, False),  # số thực
        (None, None, False),
    ],
)
def test_validate_quantity(quantity, max_stock, expected):
    assert validators.validate_quantity(quantity, max_stock) is expected


# ---------------------------------------------------------------- add_to_cart
def test_add_valid_book(db, make_book):
    book = make_book(stock=10)
    assert cart_service.add_to_cart(db, {}, book.id, 2) == {str(book.id): 2}


def test_add_accumulates_existing_quantity_and_does_not_mutate_input(db, make_book):
    book = make_book(stock=10)
    original = {str(book.id): 3}
    new_cart = cart_service.add_to_cart(db, original, book.id, 4)
    assert new_cart[str(book.id)] == 7 and original[str(book.id)] == 3


def test_add_unknown_book(db):
    with pytest.raises(NotFoundError):
        cart_service.add_to_cart(db, {}, 9999, 1)


def test_add_none_book_id(db):
    with pytest.raises(NotFoundError):
        cart_service.add_to_cart(db, {}, None, 1)


def test_add_out_of_stock_book(db, make_book):
    book = make_book(stock=0)
    with pytest.raises(InsufficientStockError):
        cart_service.add_to_cart(db, {}, book.id, 1)


@pytest.mark.parametrize("quantity", [0, -3, None, "2", 1.5])
def test_add_invalid_quantity(db, make_book, quantity):
    book = make_book(stock=10)
    with pytest.raises(ValidationError):
        cart_service.add_to_cart(db, {}, book.id, quantity)


def test_add_quantity_exceeding_stock(db, make_book):
    book = make_book(stock=3)
    with pytest.raises(InsufficientStockError):
        cart_service.add_to_cart(db, {}, book.id, 4)


def test_add_exactly_stock_is_allowed_but_one_more_is_not(db, make_book):
    book = make_book(stock=3)
    cart = cart_service.add_to_cart(db, {}, book.id, 3)
    with pytest.raises(InsufficientStockError):
        cart_service.add_to_cart(db, cart, book.id, 1)  # cộng dồn vượt tồn kho


# ---------------------------------------------------------------- update / remove
def test_update_quantity(db, make_book):
    book = make_book(stock=10)
    assert cart_service.update_cart_item(db, {str(book.id): 1}, book.id, 6) == {str(book.id): 6}


@pytest.mark.parametrize("quantity", [0, -1, None])
def test_update_rejects_quantity_below_one(db, make_book, quantity):
    book = make_book(stock=10)
    with pytest.raises(ValidationError):
        cart_service.update_cart_item(db, {str(book.id): 1}, book.id, quantity)


def test_update_rejects_quantity_above_stock(db, make_book):
    book = make_book(stock=2)
    with pytest.raises(InsufficientStockError):
        cart_service.update_cart_item(db, {str(book.id): 1}, book.id, 3)


def test_update_item_not_in_cart(db, make_book):
    book = make_book()
    with pytest.raises(NotFoundError):
        cart_service.update_cart_item(db, {}, book.id, 1)


def test_update_when_book_was_deleted(db, make_book):
    book = make_book()
    cart = {str(book.id): 1}
    db.execute("DELETE FROM books WHERE id = ?", (book.id,))
    db.commit()
    with pytest.raises(NotFoundError):
        cart_service.update_cart_item(db, cart, book.id, 2)


def test_remove_item():
    assert cart_service.remove_from_cart({"1": 2, "2": 1}, 1) == {"2": 1}


def test_remove_missing_item():
    with pytest.raises(NotFoundError):
        cart_service.remove_from_cart({"1": 2}, 5)


# ---------------------------------------------------------------- tính tiền
def test_empty_cart_details(db):
    details = cart_service.get_cart_details(db, {})
    assert details["is_empty"] and details["total_amount"] == 0 and details["items"] == []


def test_cart_total_is_computed_from_database_prices(db, make_book):
    a, b = make_book("A", price=50000), make_book("B", price=120000)
    details = cart_service.get_cart_details(db, {str(a.id): 2, str(b.id): 1})
    assert details["total_amount"] == 220000 and details["total_quantity"] == 3
    assert {i["subtotal"] for i in details["items"]} == {100000, 120000}


@pytest.mark.parametrize("prices_qty, expected", [([], 0), ([(1000, 1)], 1000), ([(1000, 2), (500, 4)], 4000), ([(0, 5)], 0)])
def test_calculate_total(db, make_book, prices_qty, expected):
    items = [{"book": make_book(f"S{i}", price=p), "quantity": q} for i, (p, q) in enumerate(prices_qty)]
    assert cart_service.calculate_total(items) == expected


def test_cart_details_skip_tampered_and_deleted_entries(db, make_book):
    book = make_book(price=10000)
    tampered = {str(book.id): 1, "abc": 5, "-3": 1, "999": 2, str(make_book("Y").id): "9", "7": 0}
    details = cart_service.get_cart_details(db, tampered)
    assert [i["book"].id for i in details["items"]] == [book.id]  # chỉ giữ dòng hợp lệ


def test_count_items_ignores_non_integer_values():
    assert cart_service.count_items({"1": 2, "2": 3, "3": "x"}) == 5


# ---------------------------------------------------------------- route (Guest và User)
def test_guest_can_add_to_cart(client, make_book):
    book = make_book(stock=5)
    response = client.post("/cart/add", data={"book_id": book.id, "quantity": 2})
    assert response.status_code == 302
    assert get_cart(client) == {str(book.id): 2}


def test_add_route_defaults_quantity_to_one(client, make_book):
    book = make_book()
    client.post("/cart/add", data={"book_id": book.id})
    assert get_cart(client) == {str(book.id): 1}


def test_add_route_invalid_input_does_not_change_cart(client, make_book):
    book = make_book(stock=2)
    for data in ({"book_id": book.id, "quantity": "0"}, {"book_id": book.id, "quantity": "abc"}, {"book_id": "x", "quantity": "1"}, {"book_id": book.id, "quantity": "5"}):
        assert client.post("/cart/add", data=data).status_code == 302
    assert get_cart(client) == {}


def test_add_route_shows_error_message_after_redirect(client, make_book):
    book = make_book(stock=0)
    html = client.post("/cart/add", data={"book_id": book.id, "quantity": 1}, follow_redirects=True).get_data(as_text=True)
    assert "đã hết hàng" in html


def test_add_route_redirects_back_only_to_safe_next(client, make_book):
    book = make_book()
    ok = client.post("/cart/add", data={"book_id": book.id, "next": "/search?keyword=a"})
    evil = client.post("/cart/add", data={"book_id": book.id, "next": "https://evil.example.com"})
    assert ok.headers["Location"] == "/search?keyword=a"
    assert evil.headers["Location"].endswith("/cart")


def test_cart_page_shows_items_and_total(client, make_book):
    a, b = make_book("Sách A", price=50000), make_book("Sách B", price=25000)
    set_cart(client, {str(a.id): 2, str(b.id): 1})
    html = client.get("/cart").get_data(as_text=True)
    assert "Sách A" in html and "Sách B" in html and "125.000" in html


def test_cart_page_empty(client):
    assert "Giỏ hàng đang trống" in client.get("/cart").get_data(as_text=True)


def test_update_route(client, make_book):
    book = make_book(stock=10)
    set_cart(client, {str(book.id): 1})
    client.post("/cart/update", data={"book_id": book.id, "quantity": 4})
    assert get_cart(client) == {str(book.id): 4}


def test_update_route_rejects_invalid_quantity(client, make_book):
    book = make_book(stock=3)
    set_cart(client, {str(book.id): 2})
    client.post("/cart/update", data={"book_id": book.id, "quantity": 0})
    client.post("/cart/update", data={"book_id": book.id, "quantity": 99})
    assert get_cart(client) == {str(book.id): 2}  # giữ nguyên


def test_remove_route(client, make_book):
    a, b = make_book("A"), make_book("B")
    set_cart(client, {str(a.id): 1, str(b.id): 1})
    client.post("/cart/remove", data={"book_id": a.id})
    assert get_cart(client) == {str(b.id): 1}


def test_corrupted_cart_in_session_is_treated_as_empty(client):
    set_cart(client, "không phải dict")
    assert client.get("/cart").status_code == 200


def test_logged_in_user_cart_badge(user_client, make_book):
    book = make_book(stock=9)
    user_client.post("/cart/add", data={"book_id": book.id, "quantity": 3})
    assert 'id="cart-badge">3<' in user_client.get("/").get_data(as_text=True)
