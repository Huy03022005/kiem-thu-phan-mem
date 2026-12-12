"""UC-02: Đăng nhập hệ thống.

Hàm kiểm thử chính: auth_service.authenticate, issue_session_token, get_user_from_session, route /auth/login.
Kỹ thuật: Condition Coverage cho `user is None or not verify_password(...)`, Path Testing, Exception Testing.
"""
import pytest

from app.exceptions import AuthenticationError, ValidationError
from app.repositories import user_repository
from app.services import auth_service
from app.utils.helpers import is_safe_redirect_target
from conftest import DEFAULT_PASSWORD, get_cart, login, set_cart


# ---------------------------------------------------------------- authenticate: các đường đi
def test_authenticate_success_for_user(db, make_user):
    make_user("alice")
    assert auth_service.authenticate(db, "alice", DEFAULT_PASSWORD).username == "alice"


def test_authenticate_success_for_admin(db, make_user):
    make_user("boss", role="ADMIN")
    assert auth_service.authenticate(db, "boss", DEFAULT_PASSWORD).is_admin


def test_authenticate_username_is_case_insensitive_and_trimmed(db, make_user):
    make_user("Alice")
    assert auth_service.authenticate(db, "  alice ", DEFAULT_PASSWORD).username == "Alice"


def test_authenticate_wrong_password(db, make_user):
    make_user("alice")
    with pytest.raises(AuthenticationError):
        auth_service.authenticate(db, "alice", "SaiMatKhau1")


def test_authenticate_unknown_user_gives_same_message_as_wrong_password(db, make_user):
    """Condition Coverage: `user is None` đúng / `verify` sai đều cho CÙNG thông báo (chống dò tài khoản)."""
    make_user("alice")
    with pytest.raises(AuthenticationError) as unknown:
        auth_service.authenticate(db, "ghost", DEFAULT_PASSWORD)
    with pytest.raises(AuthenticationError) as wrong:
        auth_service.authenticate(db, "alice", "SaiMatKhau1")
    assert unknown.value.message == wrong.value.message


@pytest.mark.parametrize("username, password", [("", "x"), ("   ", "x"), (None, "x"), ("alice", ""), ("alice", None), ("", "")])
def test_authenticate_empty_fields_raise_validation_error(db, make_user, username, password):
    make_user("alice")
    with pytest.raises(ValidationError):
        auth_service.authenticate(db, username, password)


def test_authenticate_inactive_account_rejected_only_after_correct_password(db, make_user):
    make_user("locked", is_active=False)
    with pytest.raises(AuthenticationError) as ok_password:
        auth_service.authenticate(db, "locked", DEFAULT_PASSWORD)
    assert "vô hiệu hóa" in ok_password.value.message
    with pytest.raises(AuthenticationError) as bad_password:
        auth_service.authenticate(db, "locked", "SaiMatKhau1")
    assert "vô hiệu hóa" not in bad_password.value.message  # không tiết lộ trạng thái cho người chưa chứng minh được mật khẩu


# ---------------------------------------------------------------- phiên đăng nhập
def test_issue_session_token_is_stored_and_unique(db, make_user):
    user = make_user("alice")
    first = auth_service.issue_session_token(db, user.id)
    second = auth_service.issue_session_token(db, user.id)
    assert first != second and len(first) == 32
    assert user_repository.get_by_id(db, user.id).session_token == second


def test_get_user_from_session_paths(db, make_user):
    user = make_user("alice")
    token = auth_service.issue_session_token(db, user.id)
    assert auth_service.get_user_from_session(db, user.id, token).id == user.id  # hợp lệ
    assert auth_service.get_user_from_session(db, user.id, "sai-token") is None  # token sai
    assert auth_service.get_user_from_session(db, None, token) is None  # thiếu user_id
    assert auth_service.get_user_from_session(db, user.id, None) is None  # thiếu token
    assert auth_service.get_user_from_session(db, user.id, 12345) is None  # token sai kiểu
    assert auth_service.get_user_from_session(db, 9999, token) is None  # user không tồn tại
    user_repository.set_active(db, user.id, False)
    assert auth_service.get_user_from_session(db, user.id, token) is None  # tài khoản bị khóa giữa chừng


def test_get_user_from_session_after_revoke(db, make_user):
    user = make_user("alice")
    token = auth_service.issue_session_token(db, user.id)
    auth_service.revoke_session(db, user.id)
    assert auth_service.get_user_from_session(db, user.id, token) is None


def test_hash_and_verify_password():
    hashed = auth_service.hash_password("Passw0rd1")
    assert hashed != "Passw0rd1"
    assert auth_service.verify_password(hashed, "Passw0rd1")
    assert not auth_service.verify_password(hashed, "passw0rd1")


# ---------------------------------------------------------------- route
def test_login_user_redirects_home_and_sets_session(client, make_user):
    user = make_user("alice")
    response = login(client, "alice")
    assert response.status_code == 302 and response.headers["Location"] == "/"
    with client.session_transaction() as sess:
        assert sess["user_id"] == user.id and sess["token"]


def test_login_admin_redirects_to_dashboard(client, make_user):
    make_user("boss", role="ADMIN")
    assert login(client, "boss").headers["Location"].endswith("/admin/dashboard")


def test_login_wrong_password_shows_message_and_no_session(client, make_user):
    make_user("alice")
    response = login(client, "alice", "SaiMatKhau1")
    assert response.status_code == 401
    assert "Sai tên đăng nhập hoặc mật khẩu" in response.get_data(as_text=True)
    with client.session_transaction() as sess:
        assert "user_id" not in sess


def test_login_unknown_user_returns_401(client):
    assert login(client, "ghost").status_code == 401


def test_login_empty_username_returns_400(client):
    assert login(client, "", "").status_code == 400


def test_login_inactive_user_returns_401(client, make_user):
    make_user("locked", is_active=False)
    assert login(client, "locked").status_code == 401


def test_login_honours_safe_next_parameter(client, make_user):
    make_user("alice")
    assert login(client, "alice", next="/order/history").headers["Location"] == "/order/history"


@pytest.mark.parametrize("evil", ["https://evil.example.com", "//evil.example.com", "/\\evil.example.com", "javascript:alert(1)"])
def test_login_ignores_unsafe_next_parameter(client, make_user, evil):
    make_user("alice")
    assert login(client, "alice", next=evil).headers["Location"] == "/"


@pytest.mark.parametrize(
    "target, expected",
    [("/order/history", True), ("/", True), ("", False), (None, False), ("order/history", False), ("//x.com", False), ("http://x.com", False), ("/\\x.com", False)],
)
def test_is_safe_redirect_target(target, expected):
    assert is_safe_redirect_target(target) is expected


def test_guest_cart_survives_login(client, make_user):
    make_user("alice")
    set_cart(client, {"1": 2})
    login(client, "alice")
    assert get_cart(client) == {"1": 2}


def test_logged_in_user_visiting_login_page_is_redirected(user_client):
    assert user_client.get("/auth/login").status_code == 302


def test_protected_page_redirects_guest_to_login_with_next(client):
    response = client.get("/order/history")
    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"] and "next=" in response.headers["Location"]
