"""UC-11: Quản lý sách (thêm, sửa, xoá, phân trang, kiểm tra giá và tồn kho).

Hàm kiểm thử chính: admin_service.clean_book_form, create_book, update_book, delete_book, validators.validate_book_price/stock.
"""
import os

import pytest

from app.exceptions import NotFoundError, ValidationError
from app.repositories import book_repository
from app.services import admin_service
from app.utils import validators
from conftest import png_file


# ---------------------------------------------------------------- validator: Condition Coverage
@pytest.mark.parametrize(
    "price, expected",
    [
        (0, True),  # biên: giá 0 hợp lệ
        (1, True),
        (99999.5, True),
        (-1, False),  # biên: ngay dưới 0
        (-0.01, False),
        (None, False),  # nhánh "bỏ trống"
        ("100", False),  # nhánh "sai kiểu"
        (True, False),
        (float("nan"), False),
        (float("inf"), False),
    ],
)
def test_validate_book_price(price, expected):
    assert validators.validate_book_price(price) is expected


@pytest.mark.parametrize("stock, expected", [(0, True), (5, True), (-1, False), (1.5, False), ("3", False), (None, False), (True, False)])
def test_validate_stock(stock, expected):
    assert validators.validate_stock(stock) is expected


# ---------------------------------------------------------------- service
def valid_form(category, **overrides):
    form = {"title": "Sách mới", "author": "Tác giả", "price": "85000", "stock": "12", "description": "Mô tả", "category_id": str(category.id)}
    form.update(overrides)
    return form


def test_create_book_success(db, make_category):
    cat = make_category()
    book = admin_service.create_book(db, valid_form(cat), cover_filename="abc.png")
    assert (book.title, book.price, book.stock, book.cover_image, book.category_name) == ("Sách mới", 85000, 12, "abc.png", cat.name)


def test_create_book_without_cover_uses_empty_string(db, make_category):
    assert admin_service.create_book(db, valid_form(make_category())).cover_image == ""


@pytest.mark.parametrize(
    "overrides, bad_field",
    [
        ({"title": ""}, "title"),
        ({"title": "x" * 201}, "title"),
        ({"author": "  "}, "author"),
        ({"price": "-1"}, "price"),
        ({"price": "abc"}, "price"),
        ({"price": ""}, "price"),
        ({"price": "12.5"}, "price"),
        ({"stock": "-5"}, "stock"),
        ({"stock": "xyz"}, "stock"),
        ({"category_id": "9999"}, "category_id"),
        ({"category_id": ""}, "category_id"),
        ({"description": "x" * 2001}, "description"),
    ],
)
def test_create_book_invalid_fields(db, make_category, overrides, bad_field):
    cat = make_category()
    with pytest.raises(ValidationError) as exc:
        admin_service.create_book(db, valid_form(cat, **overrides))
    assert bad_field in exc.value.errors
    assert book_repository.count_all(db) == 0  # dữ liệu sai không được lưu


def test_clean_book_form_collects_all_errors_at_once(db):
    with pytest.raises(ValidationError) as exc:
        admin_service.clean_book_form(db, {})
    assert set(exc.value.errors) == {"title", "author", "price", "stock", "category_id"}


def test_update_book_changes_price_stock_and_keeps_cover(db, make_category):
    cat = make_category()
    book = admin_service.create_book(db, valid_form(cat), cover_filename="keep.png")
    updated = admin_service.update_book(db, book.id, valid_form(cat, price="1000", stock="0", title="Tên mới"))
    assert (updated.price, updated.stock, updated.title) == (1000, 0, "Tên mới")
    assert updated.cover_image == "keep.png"  # cover_filename=None => giữ ảnh cũ


def test_update_book_replaces_cover_when_new_given(db, make_category):
    cat = make_category()
    book = admin_service.create_book(db, valid_form(cat), cover_filename="old.png")
    assert admin_service.update_book(db, book.id, valid_form(cat), cover_filename="new.png").cover_image == "new.png"


def test_update_book_negative_price_rejected_and_unchanged(db, make_category):
    cat = make_category()
    book = admin_service.create_book(db, valid_form(cat))
    with pytest.raises(ValidationError):
        admin_service.update_book(db, book.id, valid_form(cat, price="-10"))
    assert book_repository.get_by_id(db, book.id).price == 85000


def test_update_book_not_found(db, make_category):
    with pytest.raises(NotFoundError):
        admin_service.update_book(db, 999, valid_form(make_category()))


def test_delete_book(db, make_book):
    book = make_book()
    admin_service.delete_book(db, book.id)
    assert book_repository.get_by_id(db, book.id) is None


def test_delete_book_not_found(db):
    with pytest.raises(NotFoundError):
        admin_service.delete_book(db, 999)


def test_admin_list_books_paginates_and_searches(db, make_book):
    for i in range(12):
        make_book(f"Sách {i}")
    make_book("Đặc biệt", "Tác giả lạ")
    assert len(admin_service.list_books(db, per_page=10)["books"]) == 10
    assert len(admin_service.list_books(db, page=2, per_page=10)["books"]) == 3
    assert [b.title for b in admin_service.list_books(db, keyword="ĐẶC BIỆT")["books"]] == ["Đặc biệt"]


# ---------------------------------------------------------------- route
def test_book_pages_forbidden_for_normal_user(user_client, make_book):
    book = make_book()
    for path in ("/admin/books", "/admin/books/create", f"/admin/books/edit/{book.id}"):
        assert user_client.get(path).status_code == 403


def test_admin_book_list_page(admin_client, make_book):
    make_book("Hiển thị trong admin")
    assert "Hiển thị trong admin" in admin_client.get("/admin/books").get_data(as_text=True)


def test_admin_creates_book_with_cover_upload(admin_client, db, make_category, app):
    cat = make_category()
    data = valid_form(cat)
    data["cover"] = png_file()
    response = admin_client.post("/admin/books/create", data=data, content_type="multipart/form-data")
    assert response.status_code == 302
    book = book_repository.list_books(db)[0]
    assert book.cover_image.endswith(".png")
    assert os.path.exists(os.path.join(app.config["UPLOAD_FOLDER"], book.cover_image))


def test_admin_create_book_rejects_non_image_upload(admin_client, db, make_category):
    data = valid_form(make_category())
    data["cover"] = png_file("virus.exe")
    response = admin_client.post("/admin/books/create", data=data, content_type="multipart/form-data")
    assert response.status_code == 400 and book_repository.count_all(db) == 0


def test_admin_create_book_invalid_data_shows_errors_and_keeps_input(admin_client, db, make_category):
    html = admin_client.post("/admin/books/create", data=valid_form(make_category(), price="-5", title="Giữ lại")).get_data(as_text=True)
    assert "Giá không được âm" in html and "Giữ lại" in html and book_repository.count_all(db) == 0


def test_admin_edit_page_prefills_values(admin_client, make_book):
    book = make_book("Tên cũ", price=12345)
    html = admin_client.get(f"/admin/books/edit/{book.id}").get_data(as_text=True)
    assert 'value="Tên cũ"' in html and 'value="12345"' in html


def test_admin_edit_unknown_book_returns_404(admin_client):
    assert admin_client.get("/admin/books/edit/9999").status_code == 404


def test_admin_updates_book_via_post(admin_client, db, make_book):
    book = make_book(price=1000)
    form = {"title": "Đã sửa", "author": "A", "price": "2000", "stock": "4", "description": "", "category_id": str(book.category_id)}
    admin_client.post(f"/admin/books/edit/{book.id}", data=form, content_type="multipart/form-data")
    assert (book_repository.get_by_id(db, book.id).title, book_repository.get_by_id(db, book.id).price) == ("Đã sửa", 2000)


def test_admin_deletes_book_via_post_only(admin_client, db, make_book):
    book = make_book()
    assert admin_client.get(f"/admin/books/delete/{book.id}").status_code == 405
    assert book_repository.get_by_id(db, book.id) is not None
    admin_client.post(f"/admin/books/delete/{book.id}")
    assert book_repository.get_by_id(db, book.id) is None


def test_user_cannot_delete_book(user_client, db, make_book):
    book = make_book()
    assert user_client.post(f"/admin/books/delete/{book.id}").status_code == 403
    assert book_repository.get_by_id(db, book.id) is not None
