"""Kiểm tra dữ liệu mẫu đáp ứng yêu cầu đề bài: 1 ADMIN, >=5 USER, >=8 danh mục, >=30 sách, đơn hàng đủ trạng thái."""
import pytest

from app.seed import ADMIN, USER_PASSWORD, seed_database
from app.services import auth_service


@pytest.fixture
def seeded(db):
    assert seed_database(db) is True
    return db


def scalar(db, sql):
    return db.execute(sql).fetchone()[0]


def test_seed_meets_minimum_quantities(seeded):
    assert scalar(seeded, "SELECT COUNT(*) FROM users WHERE role = 'ADMIN'") == 1
    assert scalar(seeded, "SELECT COUNT(*) FROM users WHERE role = 'USER'") >= 5
    assert scalar(seeded, "SELECT COUNT(*) FROM categories") >= 8
    assert scalar(seeded, "SELECT COUNT(*) FROM books") >= 30


def test_seed_orders_cover_all_statuses(seeded):
    statuses = {r[0] for r in seeded.execute("SELECT DISTINCT status FROM orders")}
    assert statuses == {"PENDING", "SHIPPING", "COMPLETED", "CANCELLED"}


def test_seed_order_totals_match_items(seeded):
    rows = seeded.execute(
        "SELECT o.id, o.total_amount, SUM(i.unit_price * i.quantity) AS calc FROM orders o JOIN order_items i ON i.order_id = o.id GROUP BY o.id"
    ).fetchall()
    assert rows and all(r["total_amount"] == r["calc"] for r in rows)


def test_seed_stock_is_never_negative_and_has_an_out_of_stock_book(seeded):
    assert scalar(seeded, "SELECT MIN(stock) FROM books") == 0
    assert scalar(seeded, "SELECT COUNT(*) FROM books WHERE stock = 0") >= 1


def test_seed_passwords_are_hashed_and_documented_credentials_work(seeded):
    admin_hash = scalar(seeded, "SELECT password_hash FROM users WHERE username = 'admin'")
    assert ADMIN["password"] not in admin_hash
    assert auth_service.authenticate(seeded, "admin", ADMIN["password"]).is_admin
    assert auth_service.authenticate(seeded, "user1", USER_PASSWORD).role == "USER"


def test_seed_is_idempotent_unless_reset(seeded):
    assert seed_database(seeded) is False  # đã có dữ liệu => không nạp lại
    before = scalar(seeded, "SELECT COUNT(*) FROM books")
    assert seed_database(seeded, reset=True) is True
    assert scalar(seeded, "SELECT COUNT(*) FROM books") == before  # reset rồi nạp lại, không nhân đôi
