"""UC-01: Đăng ký tài khoản.

Hàm kiểm thử chính: validators.*, auth_service.validate_registration_data, auth_service.register_user.
Kỹ thuật: Condition Coverage (validator), Branch Coverage (register_user), Exception Testing (IntegrityError).
"""
import sqlite3

import pytest

from app.exceptions import ConflictError, ValidationError
from app.repositories import user_repository
from app.services import auth_service
from app.utils import validators


# ---------------------------------------------------------------- validator: Condition Coverage
@pytest.mark.parametrize(
    "username, expected",
    [
        ("abc", True),  # đúng biên dưới 3 ký tự
        ("a" * 30, True),  # đúng biên trên 30 ký tự
        ("nguyen.van_A1", True),  # đủ loại ký tự cho phép
        ("ab", False),  # ngắn hơn 3
        ("a" * 31, False),  # dài hơn 30
        ("có dấu", False),  # chứa ký tự có dấu và khoảng trắng
        ("user@name", False),  # ký tự đặc biệt
        ("abc\n", False),  # ký tự xuống dòng ở cuối không được lọt qua
        ("", False),
        (None, False),  # không phải chuỗi
        (123, False),
    ],
)
def test_validate_username(username, expected):
    assert validators.validate_username(username) is expected


@pytest.mark.parametrize(
    "email, expected",
    [
        ("a@b.com", True),
        ("nguyen.van+test@mail.example.vn", True),
        ("khong-co-a-cong.com", False),
        ("a@b", False),  # thiếu phần mở rộng tên miền
        ("@b.com", False),
        ("a b@c.com", False),
        ("a" * 120 + "@b.com", False),  # dài quá 120 ký tự
        (None, False),
    ],
)
def test_validate_email(email, expected):
    assert validators.validate_email(email) is expected


@pytest.mark.parametrize(
    "password, expected",
    [
        ("Passw0rd1", True),
        ("abcdefg1", True),  # đúng biên 8 ký tự
        ("abcdefg", False),  # 7 ký tự: thiếu độ dài (và thiếu số)
        ("abcdefgh", False),  # đủ dài nhưng thiếu chữ số
        ("12345678", False),  # đủ dài nhưng thiếu chữ cái
        ("a1" * 65, False),  # 130 ký tự: vượt giới hạn 128
        ("", False),
        (None, False),
    ],
)
def test_validate_password(password, expected):
    assert validators.validate_password(password) is expected


# ---------------------------------------------------------------- service: Branch Coverage
def test_register_success_saves_hashed_password_and_role_user(db):
    user = auth_service.register_user(db, "newuser", "new@example.com", "Passw0rd1", "Passw0rd1", full_name="Người Mới")
    row = db.execute("SELECT * FROM users WHERE id = ?", (user.id,)).fetchone()
    assert row["username"] == "newuser"
    assert row["role"] == "USER"  # luôn là USER
    assert row["password_hash"] != "Passw0rd1"  # không lưu mật khẩu dạng văn bản
    assert auth_service.verify_password(row["password_hash"], "Passw0rd1")
    assert row["full_name"] == "Người Mới"


def test_register_trims_username_and_email(db):
    user = auth_service.register_user(db, "  spaced  ", "  s@example.com ", "Passw0rd1", "Passw0rd1")
    assert (user.username, user.email) == ("spaced", "s@example.com")


def test_register_duplicate_username_is_case_insensitive(db, make_user):
    make_user("Existing")
    with pytest.raises(ConflictError) as exc:
        auth_service.register_user(db, "existing", "other@example.com", "Passw0rd1", "Passw0rd1")
    assert "username" in exc.value.errors
    assert db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 1  # không tạo thêm dòng nào


def test_register_duplicate_email(db, make_user):
    make_user("first", email="same@example.com")
    with pytest.raises(ConflictError) as exc:
        auth_service.register_user(db, "second", "SAME@example.com", "Passw0rd1", "Passw0rd1")
    assert "email" in exc.value.errors


def test_register_duplicate_both_reports_both_fields(db, make_user):
    make_user("first", email="same@example.com")
    with pytest.raises(ConflictError) as exc:
        auth_service.register_user(db, "first", "same@example.com", "Passw0rd1", "Passw0rd1")
    assert set(exc.value.errors) == {"username", "email"}


def test_register_password_mismatch(db):
    with pytest.raises(ValidationError) as exc:
        auth_service.register_user(db, "newuser", "n@example.com", "Passw0rd1", "Passw0rd2")
    assert "confirm_password" in exc.value.errors
    assert user_repository.get_by_username(db, "newuser") is None


def test_register_weak_password_reports_only_password_error(db):
    # Nhánh elif: khi mật khẩu đã sai định dạng thì KHÔNG báo thêm lỗi xác nhận.
    with pytest.raises(ValidationError) as exc:
        auth_service.register_user(db, "newuser", "n@example.com", "short", "different")
    assert "password" in exc.value.errors and "confirm_password" not in exc.value.errors


@pytest.mark.parametrize(
    "username, email, password, confirm, bad_field",
    [
        ("", "a@b.com", "Passw0rd1", "Passw0rd1", "username"),
        ("abc", "", "Passw0rd1", "Passw0rd1", "email"),
        ("abc", "a@b.com", "", "", "password"),
        (None, None, None, None, "username"),  # mọi trường bị bỏ trống
        ("abc", "khong-hop-le", "Passw0rd1", "Passw0rd1", "email"),
    ],
)
def test_register_empty_or_invalid_input(db, username, email, password, confirm, bad_field):
    with pytest.raises(ValidationError) as exc:
        auth_service.register_user(db, username, email, password, confirm)
    assert bad_field in exc.value.errors
    assert db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0


def test_register_full_name_too_long(db):
    with pytest.raises(ValidationError) as exc:
        auth_service.register_user(db, "newuser", "n@example.com", "Passw0rd1", "Passw0rd1", full_name="x" * 101)
    assert "full_name" in exc.value.errors


@pytest.mark.parametrize("role, allowed", [(None, True), ("", True), ("USER", True), ("user", True), ("ADMIN", False), ("admin", False), ("SUPERUSER", False)])
def test_register_requested_role_condition_coverage(db, role, allowed):
    """Điều kiện `requested_role and upper() != 'USER'`: phủ cả None, rỗng, USER và các role khác."""
    if allowed:
        assert auth_service.register_user(db, "newuser", "n@example.com", "Passw0rd1", "Passw0rd1", requested_role=role).role == "USER"
    else:
        with pytest.raises(ValidationError):
            auth_service.register_user(db, "newuser", "n@example.com", "Passw0rd1", "Passw0rd1", requested_role=role)
        assert user_repository.get_by_username(db, "newuser") is None


# ---------------------------------------------------------------- Exception Testing
def test_register_race_condition_integrity_error_is_converted_and_rolled_back(db, make_user, monkeypatch):
    """Giả lập hai request cùng lọt qua bước kiểm tra trùng: ràng buộc UNIQUE phải là chốt chặn cuối."""
    make_user("racer")
    monkeypatch.setattr(user_repository, "get_by_username", lambda *_: None)
    monkeypatch.setattr(user_repository, "get_by_email", lambda *_: None)
    with pytest.raises(ConflictError):
        auth_service.register_user(db, "racer", "racer2@example.com", "Passw0rd1", "Passw0rd1")
    assert not db.in_transaction  # đã rollback
    assert db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 1


def test_database_rejects_invalid_role_directly(db):
    """Ràng buộc CHECK ở tầng database: ngay cả khi code lỗi cũng không có role lạ."""
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("INSERT INTO users (username, email, password_hash, role) VALUES ('x', 'x@x.com', 'h', 'ROOT')")


# ---------------------------------------------------------------- route (tích hợp)
def test_register_page_renders(client):
    assert client.get("/auth/register").status_code == 200


def test_register_post_success_redirects_to_login_and_persists(client, db):
    data = {"username": "newuser", "email": "n@example.com", "password": "Passw0rd1", "confirm_password": "Passw0rd1"}
    response = client.post("/auth/register", data=data)
    assert response.status_code == 302 and response.headers["Location"].endswith("/auth/login")
    assert user_repository.get_by_username(db, "newuser").role == "USER"


def test_register_post_cannot_self_assign_admin(client, db):
    data = {"username": "hacker", "email": "h@example.com", "password": "Passw0rd1", "confirm_password": "Passw0rd1", "role": "ADMIN"}
    response = client.post("/auth/register", data=data)
    assert response.status_code == 400
    assert user_repository.get_by_username(db, "hacker") is None


def test_register_post_duplicate_returns_409_and_keeps_input_but_not_password(client, make_user):
    make_user("taken")
    data = {"username": "taken", "email": "t@example.com", "password": "Passw0rd1", "confirm_password": "Passw0rd1"}
    response = client.post("/auth/register", data=data)
    html = response.get_data(as_text=True)
    assert response.status_code == 409
    assert 'value="taken"' in html  # giữ lại username đã nhập
    assert "Passw0rd1" not in html  # không bao giờ in lại mật khẩu


def test_logged_in_user_is_redirected_away_from_register(user_client):
    assert user_client.get("/auth/register").status_code == 302
