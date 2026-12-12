"""Kiểm thử tầng HTTP: API JSON, trang lỗi 403/404/405/500, CSRF, phương thức nguy hiểm, rò rỉ thông tin.

Đây là test tích hợp: đi qua toàn bộ route -> service -> repository -> SQLite.
"""
import re

import pytest

from app import create_app
from app.config import TestingConfig
from app.services import book_service


# ---------------------------------------------------------------- API JSON
def test_api_books_list(client, make_book):
    make_book("Sách API", "Tác giả API", 12000, 3)
    data = client.get("/api/books").get_json()
    assert data["items"][0] == {"id": 1, "title": "Sách API", "author": "Tác giả API", "price": 12000, "stock": 3, "description": "", "category_id": 1, "category_name": "Danh mục mặc định"}
    assert data["pagination"]["total"] == 1


def test_api_books_search_and_category_filter(client, make_category, make_book):
    a, b = make_category("A"), make_category("B")
    make_book("Python cơ bản", category=a)
    make_book("Java nâng cao", category=b)
    assert [i["title"] for i in client.get("/api/books?keyword=python").get_json()["items"]] == ["Python cơ bản"]
    assert [i["title"] for i in client.get(f"/api/books?category_id={b.id}").get_json()["items"]] == ["Java nâng cao"]


def test_api_book_detail(client, make_book):
    book = make_book("Chi tiết")
    assert client.get(f"/api/books/{book.id}").get_json()["title"] == "Chi tiết"


def test_api_errors_are_json_not_html(client):
    response = client.get("/api/books/9999")
    assert response.status_code == 404 and response.is_json and response.get_json()["status"] == 404
    assert client.get("/api/books?category_id=9999").status_code == 404


def test_api_never_returns_sensitive_fields(client, make_book):
    make_book()
    body = client.get("/api/books").get_data(as_text=True)
    assert "password" not in body and "token" not in body


# ---------------------------------------------------------------- trang lỗi
def test_404_page_is_friendly_html(client):
    response = client.get("/trang-khong-ton-tai")
    html = response.get_data(as_text=True)
    assert response.status_code == 404 and "Không tìm thấy trang" in html and "Traceback" not in html


def test_403_page_for_normal_user_on_admin_area(user_client):
    response = user_client.get("/admin/dashboard")
    assert response.status_code == 403 and "Không có quyền truy cập" in response.get_data(as_text=True)


def test_405_page_for_wrong_method(client):
    assert client.get("/cart/add").status_code == 405


@pytest.fixture
def prod_like_client(db_path, tmp_path, db):
    """App không cho exception 'nổi' ra ngoài như môi trường production: lỗi phải thành trang 500."""
    application = create_app(TestingConfig, {"DATABASE": db_path, "UPLOAD_FOLDER": str(tmp_path / "u"), "PROPAGATE_EXCEPTIONS": False})
    return application.test_client()


def test_500_page_hides_internal_details(prod_like_client, monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("mật khẩu database là 12345")

    monkeypatch.setattr(book_service, "get_catalog_page", boom)
    response = prod_like_client.get("/")
    html = response.get_data(as_text=True)
    assert response.status_code == 500 and "Lỗi hệ thống" in html
    assert "12345" not in html and "RuntimeError" not in html  # không rò rỉ chi tiết lỗi


def test_500_on_api_is_json(prod_like_client, monkeypatch):
    monkeypatch.setattr(book_service, "search_books", lambda *a, **k: 1 / 0)
    response = prod_like_client.get("/api/books?keyword=abc")
    assert response.status_code == 500 and response.is_json


def test_oversized_upload_returns_413(admin_client, app, make_category):
    import io

    app.config["MAX_CONTENT_LENGTH"] = 100
    data = {"title": "x", "author": "y", "price": "1", "stock": "1", "category_id": str(make_category().id), "cover": (io.BytesIO(b"0" * 5000), "big.png")}
    assert admin_client.post("/admin/books/create", data=data, content_type="multipart/form-data").status_code == 413


# ---------------------------------------------------------------- CSRF
@pytest.fixture
def csrf_app(db_path, tmp_path, db):
    return create_app(TestingConfig, {"DATABASE": db_path, "UPLOAD_FOLDER": str(tmp_path / "u"), "WTF_CSRF_ENABLED": True})


def test_post_without_csrf_token_is_rejected(csrf_app, make_book):
    book = make_book()
    client = csrf_app.test_client()
    response = client.post("/cart/add", data={"book_id": book.id})
    assert response.status_code == 400 and "CSRF" in response.get_data(as_text=True)
    with client.session_transaction() as sess:
        assert "cart" not in sess  # không có thay đổi nào xảy ra


def test_post_with_valid_csrf_token_is_accepted(csrf_app, make_book):
    book = make_book()
    client = csrf_app.test_client()
    page = client.get(f"/book/{book.id}").get_data(as_text=True)
    token = re.search(r'name="csrf_token" value="([^"]+)"', page).group(1)
    response = client.post("/cart/add", data={"book_id": book.id, "csrf_token": token})
    assert response.status_code == 302


def test_login_form_without_csrf_token_is_rejected(csrf_app, make_user):
    make_user("alice")
    assert csrf_app.test_client().post("/auth/login", data={"username": "alice", "password": "Passw0rd1"}).status_code == 400


def test_every_post_form_in_templates_contains_csrf_token(app):
    """Quét template: mọi <form method="post"> phải có csrf_token ngay trong form."""
    import pathlib

    problems = []
    for path in pathlib.Path(app.root_path, "templates").rglob("*.html"):
        text = path.read_text(encoding="utf-8")
        for form in re.findall(r'<form[^>]*method="post"[^>]*>.*?</form>', text, flags=re.S):
            if "csrf()" not in form and "csrf_token" not in form:
                problems.append(path.name)
    assert problems == []


# ---------------------------------------------------------------- thao tác nguy hiểm không được dùng GET
@pytest.mark.parametrize(
    "path",
    [
        "/admin/categories/create", "/admin/categories/update/1", "/admin/categories/delete/1",
        "/admin/books/delete/1", "/admin/orders/delete/1", "/admin/orders/update-status",
        "/cart/add", "/cart/update", "/cart/remove",
    ],
)
def test_state_changing_routes_reject_get(admin_client, path):
    assert admin_client.get(path).status_code == 405


# ---------------------------------------------------------------- phân quyền tổng hợp
ADMIN_GET_PATHS = ["/admin/dashboard", "/admin/books", "/admin/books/create", "/admin/categories", "/admin/customers", "/admin/orders", "/admin/export-excel"]


@pytest.mark.parametrize("path", ADMIN_GET_PATHS)
def test_all_admin_pages_block_guest_and_user_but_allow_admin(client, user_client, admin_client, path):
    assert client.get(path).status_code == 302
    assert user_client.get(path).status_code == 403
    assert admin_client.get(path).status_code == 200


def test_password_hash_never_appears_in_any_admin_or_user_page(app, db, make_user, make_book, make_order, admin_client):
    user = make_user("khach")
    make_order(user, [(make_book(), 1)])
    secret = db.execute("SELECT password_hash FROM users WHERE username = 'khach'").fetchone()[0]
    for path in ("/admin/customers", "/admin/orders", "/admin/dashboard", "/admin/orders/1", "/"):
        assert secret not in admin_client.get(path).get_data(as_text=True)


def test_user_cannot_escalate_role_through_any_form_field(client, db):
    from app.repositories import user_repository

    data = {"username": "sneaky", "email": "s@example.com", "password": "Passw0rd1", "confirm_password": "Passw0rd1", "role": "ADMIN", "is_admin": "1"}
    client.post("/auth/register", data=data)
    assert user_repository.get_by_username(db, "sneaky") is None
