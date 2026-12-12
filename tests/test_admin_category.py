"""UC-10: Quản lý danh mục sách (CRUD, kiểm tra trùng tên, không xoá danh mục đang có sách)."""
import pytest

from app.exceptions import ConflictError, NotFoundError, ValidationError
from app.repositories import category_repository
from app.services import admin_service


def test_create_category(db):
    cat = admin_service.create_category(db, "  Văn học  ", " Mô tả ")
    assert (cat.name, cat.description) == ("Văn học", "Mô tả")
    assert category_repository.get_by_id(db, cat.id) is not None


@pytest.mark.parametrize("name", ["", "   ", None, "x" * 101])
def test_create_category_invalid_name(db, name):
    with pytest.raises(ValidationError):
        admin_service.create_category(db, name)


def test_create_category_description_too_long(db):
    with pytest.raises(ValidationError):
        admin_service.create_category(db, "Hợp lệ", "x" * 501)


@pytest.mark.parametrize("duplicate", ["Văn học", "văn học", "VĂN HỌC", "  Văn Học "])
def test_create_category_duplicate_name_ignores_case_and_diacritic_case(db, make_category, duplicate):
    make_category("Văn học")
    with pytest.raises(ConflictError):
        admin_service.create_category(db, duplicate)
    assert len(category_repository.get_all(db)) == 1


def test_different_diacritics_are_different_names(db, make_category):
    make_category("Văn học")
    assert admin_service.create_category(db, "Van hoc").id  # khác dấu => tên khác


def test_update_category_name_and_description(db, make_category):
    cat = make_category("Cũ", "mô tả cũ")
    updated = admin_service.update_category(db, cat.id, "Mới", "mô tả mới")
    assert (updated.name, updated.description) == ("Mới", "mô tả mới")


def test_update_category_keeping_same_name_is_allowed(db, make_category):
    """exclude_id: sửa riêng mô tả không bị báo trùng với chính nó."""
    cat = make_category("Giữ tên")
    assert admin_service.update_category(db, cat.id, "Giữ tên", "chỉ đổi mô tả").description == "chỉ đổi mô tả"


def test_update_category_to_name_of_another_is_conflict(db, make_category):
    make_category("A")
    b = make_category("B")
    with pytest.raises(ConflictError):
        admin_service.update_category(db, b.id, "a", "")


def test_update_category_not_found(db):
    with pytest.raises(NotFoundError):
        admin_service.update_category(db, 999, "X", "")


def test_delete_empty_category(db, make_category):
    cat = make_category("Trống")
    admin_service.delete_category(db, cat.id)
    assert category_repository.get_by_id(db, cat.id) is None


def test_delete_category_in_use_is_blocked(db, make_category, make_book):
    cat = make_category("Có sách")
    make_book(category=cat)
    with pytest.raises(ConflictError):
        admin_service.delete_category(db, cat.id)
    assert category_repository.get_by_id(db, cat.id) is not None


def test_delete_category_not_found(db):
    with pytest.raises(NotFoundError):
        admin_service.delete_category(db, 999)


def test_list_categories_includes_book_count(db, make_category, make_book):
    cat = make_category("Đếm sách")
    make_book("1", category=cat)
    make_book("2", category=cat)
    assert category_repository.get_all(db)[0].book_count == 2


# ---------------------------------------------------------------- route + phân quyền
def test_category_page_forbidden_for_normal_user(user_client):
    assert user_client.get("/admin/categories").status_code == 403


def test_category_page_redirects_guest(client):
    assert client.get("/admin/categories").status_code == 302


def test_admin_creates_category_via_post(admin_client, db):
    admin_client.post("/admin/categories/create", data={"name": "Mới tạo", "description": "d"})
    assert category_repository.get_by_name(db, "Mới tạo") is not None


def test_admin_create_duplicate_shows_error_and_does_not_duplicate(admin_client, db, make_category):
    make_category("Trùng")
    html = admin_client.post("/admin/categories/create", data={"name": "TRÙNG"}, follow_redirects=True).get_data(as_text=True)
    assert "đã tồn tại" in html and len(category_repository.get_all(db)) == 1


def test_admin_updates_and_deletes_category(admin_client, db, make_category):
    cat = make_category("Sửa tôi")
    admin_client.post(f"/admin/categories/update/{cat.id}", data={"name": "Đã sửa", "description": ""})
    assert category_repository.get_by_id(db, cat.id).name == "Đã sửa"
    admin_client.post(f"/admin/categories/delete/{cat.id}")
    assert category_repository.get_by_id(db, cat.id) is None


def test_user_cannot_create_or_delete_category(user_client, db, make_category):
    cat = make_category("Bảo vệ")
    assert user_client.post("/admin/categories/create", data={"name": "Hack"}).status_code == 403
    assert user_client.post(f"/admin/categories/delete/{cat.id}").status_code == 403
    assert category_repository.get_by_id(db, cat.id) is not None


def test_delete_category_does_not_accept_get(admin_client, db, make_category):
    cat = make_category("Không xoá bằng GET")
    assert admin_client.get(f"/admin/categories/delete/{cat.id}").status_code == 405
    assert category_repository.get_by_id(db, cat.id) is not None
