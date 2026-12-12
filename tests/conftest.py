"""Fixture dùng chung cho toàn bộ test.

Nguyên tắc: MỖI test có một file SQLite tạm riêng (tmp_path) nên
- không bao giờ chạm vào database development (instance/bookshop.db);
- test không phụ thuộc thứ tự chạy và không ảnh hưởng lẫn nhau.
"""
import io

import pytest

from app import create_app
from app.config import TestingConfig
from app.db import connect, init_db
from app.repositories import book_repository, category_repository, order_repository, user_repository
from app.services import auth_service

DEFAULT_PASSWORD = "Passw0rd1"


@pytest.fixture(autouse=True)
def fast_password_hashing(monkeypatch):
    """Dùng thuật toán băm nhẹ trong test để chạy nhanh (logic băm/kiểm tra vẫn là thật)."""
    monkeypatch.setattr(auth_service, "PASSWORD_HASH_METHOD", "pbkdf2:sha256:1000")


@pytest.fixture
def db_path(tmp_path):
    return str(tmp_path / "test.db")


@pytest.fixture
def app(db_path, tmp_path):
    """Ứng dụng Flask dùng database tạm đã có đủ bảng (chưa có dữ liệu)."""
    init_db(db_path)
    return create_app(TestingConfig, {"DATABASE": db_path, "UPLOAD_FOLDER": str(tmp_path / "uploads")})


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def db(db_path):
    """Kết nối riêng tới CÙNG file database của ``app`` để gọi service trực tiếp và kiểm tra dữ liệu."""
    init_db(db_path)  # tạo bảng nếu test chỉ dùng ``db`` mà không dùng ``app`` (an toàn khi gọi lại)
    conn = connect(db_path)
    yield conn
    conn.close()


# ----------------------------------------------------------------------- factory tạo dữ liệu


@pytest.fixture
def make_user(db):
    def _make(username="user1", password=DEFAULT_PASSWORD, role="USER", email=None, full_name="", is_active=True):
        user_id = user_repository.create(
            db, username, email or f"{username}@example.com", auth_service.hash_password(password), role, full_name
        )
        if not is_active:
            user_repository.set_active(db, user_id, False)
        db.commit()
        return user_repository.get_by_id(db, user_id)

    return _make


@pytest.fixture
def make_category(db):
    def _make(name="Văn học", description=""):
        category_id = category_repository.create(db, name, description)
        db.commit()
        return category_repository.get_by_id(db, category_id)

    return _make


@pytest.fixture
def make_book(db, make_category):
    def _make(title="Sách mẫu", author="Tác giả mẫu", price=100000, stock=10, category=None, description=""):
        if category is None:
            category = category_repository.get_by_name(db, "Danh mục mặc định") or make_category("Danh mục mặc định")
        book_id = book_repository.create(db, title, author, price, stock, description, "", category.id)
        db.commit()
        return book_repository.get_by_id(db, book_id)

    return _make


@pytest.fixture
def make_order(db):
    """Tạo đơn hàng trực tiếp qua repository (KHÔNG trừ kho) để dựng trạng thái cho test."""

    def _make(user, lines, status="PENDING", created_at=None):
        total = sum(book.price * qty for book, qty in lines)
        order_id = order_repository.create_order(
            db, user.id, "Người nhận", "0912345678", "12 Phố Huế, Hà Nội", total, status, created_at
        )
        for book, qty in lines:
            order_repository.add_item(db, order_id, book.id, book.title, book.price, qty)
        db.commit()
        return order_repository.get_by_id(db, order_id)

    return _make


# ----------------------------------------------------------------------- đăng nhập


def login(client, username, password=DEFAULT_PASSWORD, **extra):
    return client.post("/auth/login", data={"username": username, "password": password, **extra})


@pytest.fixture
def user_client(app, make_user):
    """Test client đã đăng nhập với tài khoản USER 'buyer'."""
    make_user("buyer", full_name="Người Mua")
    c = app.test_client()
    assert login(c, "buyer").status_code == 302
    return c


@pytest.fixture
def admin_client(app, make_user):
    """Test client đã đăng nhập với tài khoản ADMIN 'boss'."""
    make_user("boss", role="ADMIN", full_name="Quản Trị")
    c = app.test_client()
    assert login(c, "boss").status_code == 302
    return c


def png_file(name="cover.png"):
    """Tạo file ảnh giả (đủ dùng để kiểm tra đuôi file) cho test tải ảnh bìa."""
    return (io.BytesIO(b"\x89PNG\r\n\x1a\n" + b"0" * 32), name)


def get_cart(client):
    """Đọc giỏ hàng đang lưu trong session của test client."""
    with client.session_transaction() as sess:
        return dict(sess.get("cart", {}))


def set_cart(client, cart):
    with client.session_transaction() as sess:
        sess["cart"] = cart
