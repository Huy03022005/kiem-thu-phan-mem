"""UC-09: Xem lịch sử và chi tiết đơn hàng (kiểm tra quyền sở hữu)."""
import pytest

from app.exceptions import NotFoundError, PermissionDeniedError
from app.services import order_service


def test_user_orders_contains_only_own_orders_newest_first(db, make_user, make_book, make_order):
    alice, bob = make_user("alice"), make_user("bob")
    book = make_book()
    first = make_order(alice, [(book, 1)])
    second = make_order(alice, [(book, 2)])
    make_order(bob, [(book, 1)])
    data = order_service.get_user_orders(db, alice.id)
    assert [o.id for o in data["orders"]] == [second.id, first.id]
    assert data["pagination"]["total"] == 2


def test_user_orders_empty(db, make_user):
    assert order_service.get_user_orders(db, make_user().id)["orders"] == []


def test_user_orders_pagination(db, make_user, make_book, make_order):
    user, book = make_user(), make_book()
    for _ in range(5):
        make_order(user, [(book, 1)])
    data = order_service.get_user_orders(db, user.id, page=3, per_page=2)
    assert len(data["orders"]) == 1 and data["pagination"]["pages"] == 3


def test_order_detail_for_owner_includes_items(db, make_user, make_book, make_order):
    user, book = make_user(), make_book("Sách A", price=40000)
    order = make_order(user, [(book, 3)])
    detail = order_service.get_order_detail_for_user(db, order.id, user)
    assert detail.total_amount == 120000 and detail.items[0].book_title == "Sách A" and detail.items[0].subtotal == 120000


def test_order_detail_of_another_user_is_forbidden(db, make_user, make_book, make_order):
    alice, bob = make_user("alice"), make_user("bob")
    order = make_order(alice, [(make_book(), 1)])
    with pytest.raises(PermissionDeniedError):
        order_service.get_order_detail_for_user(db, order.id, bob)


def test_order_detail_not_found(db, make_user):
    with pytest.raises(NotFoundError):
        order_service.get_order_detail_for_user(db, 9999, make_user())


def test_order_detail_still_readable_after_book_is_deleted(db, make_user, make_book, make_order):
    user, book = make_user(), make_book("Sách sẽ bị xoá")
    order = make_order(user, [(book, 1)])
    db.execute("DELETE FROM books WHERE id = ?", (book.id,))
    db.commit()
    item = order_service.get_order_detail_for_user(db, order.id, user).items[0]
    assert item.book_id is None and item.book_title == "Sách sẽ bị xoá"


# ---------------------------------------------------------------- route
@pytest.mark.parametrize("path", ["/order/history", "/order/1"])
def test_history_pages_require_login(client, path):
    response = client.get(path)
    assert response.status_code == 302 and "/auth/login" in response.headers["Location"]


def test_history_page_lists_own_orders_only(app, make_user, make_book, make_order):
    from conftest import login

    alice, bob = make_user("alice"), make_user("bob")
    book = make_book()
    mine = make_order(alice, [(book, 1)])
    theirs = make_order(bob, [(book, 1)])
    client = app.test_client()
    login(client, "alice")
    html = client.get("/order/history").get_data(as_text=True)
    assert f"#{mine.id}<" in html and f"#{theirs.id}<" not in html


def test_history_page_empty_state(user_client):
    assert "chưa có đơn hàng" in user_client.get("/order/history").get_data(as_text=True)


def test_user_cannot_open_someone_elses_order(app, make_user, make_book, make_order):
    from conftest import login

    alice, bob = make_user("alice"), make_user("bob")
    order = make_order(bob, [(make_book(), 1)])
    client = app.test_client()
    login(client, "alice")
    assert client.get(f"/order/{order.id}").status_code == 403


def test_order_detail_page_for_owner(app, make_user, make_book, make_order):
    from conftest import login

    user = make_user("alice")
    order = make_order(user, [(make_book("Sách của Alice", price=25000), 2)])
    client = app.test_client()
    login(client, "alice")
    html = client.get(f"/order/{order.id}").get_data(as_text=True)
    assert "Sách của Alice" in html and "50.000" in html and "Chờ xử lý" in html


def test_order_detail_unknown_id_returns_404(user_client):
    assert user_client.get("/order/99999").status_code == 404
