"""UC-03: Đăng xuất hệ thống.

Trọng tâm: sau khi đăng xuất, cookie cũ KHÔNG được dùng lại (token phiên bị hủy trong database).
"""
from app.repositories import user_repository
from conftest import get_cart, login, set_cart


def test_logout_redirects_home_and_clears_session(user_client):
    response = user_client.get("/auth/logout")
    assert response.status_code == 302 and response.headers["Location"] == "/"
    with user_client.session_transaction() as sess:
        assert "user_id" not in sess and "token" not in sess


def test_logout_revokes_token_in_database(app, db, make_user):
    user = make_user("alice")
    client = app.test_client()
    login(client, "alice")
    assert user_repository.get_by_id(db, user.id).session_token is not None
    client.get("/auth/logout")
    assert user_repository.get_by_id(db, user.id).session_token is None


def test_old_session_cookie_cannot_be_reused_after_logout(app, make_user):
    """Kẻ giữ bản sao cookie cũ vẫn bị từ chối sau khi người dùng đăng xuất."""
    make_user("alice")
    client = app.test_client()
    login(client, "alice")
    stolen_cookie = client.get_cookie("session").value  # sao chép cookie khi còn đăng nhập
    client.get("/auth/logout")

    attacker = app.test_client()
    attacker.set_cookie("session", stolen_cookie)
    response = attacker.get("/order/history")
    assert response.status_code == 302 and "/auth/login" in response.headers["Location"]


def test_logout_works_with_post_and_csrf_free_testing_config(user_client):
    assert user_client.post("/auth/logout").status_code == 302


def test_logout_as_guest_is_harmless(client):
    assert client.get("/auth/logout").status_code == 302


def test_logout_clears_cart(user_client):
    set_cart(user_client, {"1": 1})
    user_client.get("/auth/logout")
    assert get_cart(user_client) == {}


def test_admin_pages_blocked_after_logout(admin_client):
    assert admin_client.get("/admin/dashboard").status_code == 200
    admin_client.get("/auth/logout")
    assert admin_client.get("/admin/dashboard").status_code == 302


def test_new_login_invalidates_previous_session_of_same_account(app, make_user):
    make_user("alice")
    first, second = app.test_client(), app.test_client()
    login(first, "alice")
    assert first.get("/order/history").status_code == 200
    login(second, "alice")
    assert second.get("/order/history").status_code == 200
    assert first.get("/order/history").status_code == 302  # phiên cũ đã bị thay thế
