"""UC-04: Duyệt sách theo danh mục và trang chủ (phân trang).

Hàm kiểm thử chính: book_service.get_catalog_page, helpers.paginate, route / và /category/<id>.
Kỹ thuật: Branch Coverage (category_id None / có / không tồn tại), Path Testing (phân trang), Exception Testing.
"""
import pytest

from app.exceptions import NotFoundError
from app.services import book_service
from app.utils.helpers import paginate


# ---------------------------------------------------------------- paginate: Branch + Boundary
@pytest.mark.parametrize(
    "total, page, per_page, exp_page, exp_pages, exp_offset",
    [
        (0, 1, 8, 1, 1, 0),  # không có dữ liệu vẫn có 1 trang rỗng
        (8, 1, 8, 1, 1, 0),  # vừa đủ một trang
        (9, 1, 8, 1, 2, 0),  # dư 1 phần tử => thêm trang
        (20, 3, 8, 3, 3, 16),  # trang cuối
        (20, 0, 8, 1, 3, 0),  # trang < 1 về trang 1
        (20, -5, 8, 1, 3, 0),
        (20, 99, 8, 3, 3, 16),  # trang vượt cuối về trang cuối
        (20, "abc", 8, 1, 3, 0),  # không phải số
        (20, 1, 0, 1, 20, 0),  # per_page không hợp lệ bị đưa về 1
    ],
)
def test_paginate(total, page, per_page, exp_page, exp_pages, exp_offset):
    result = paginate(total, page, per_page)
    assert (result["page"], result["pages"], result["offset"]) == (exp_page, exp_pages, exp_offset)
    assert result["has_prev"] is (exp_page > 1) and result["has_next"] is (exp_page < exp_pages)


# ---------------------------------------------------------------- service
def test_catalog_without_category_returns_newest_first(db, make_book):
    old = make_book("Sách cũ")
    new = make_book("Sách mới")
    data = book_service.get_catalog_page(db)
    assert [b.id for b in data["books"]] == [new.id, old.id]
    assert data["category"] is None


def test_catalog_filters_by_category(db, make_category, make_book):
    van_hoc, kinh_te = make_category("Văn học"), make_category("Kinh tế")
    in_cat = make_book("Trong danh mục", category=van_hoc)
    make_book("Ngoài danh mục", category=kinh_te)
    data = book_service.get_catalog_page(db, category_id=van_hoc.id)
    assert [b.id for b in data["books"]] == [in_cat.id]
    assert data["category"].name == "Văn học"


def test_catalog_unknown_category_raises_not_found(db):
    with pytest.raises(NotFoundError):
        book_service.get_catalog_page(db, category_id=9999)


def test_catalog_pagination_splits_pages_correctly(db, make_book):
    for i in range(10):
        make_book(f"Sách {i}")
    page1 = book_service.get_catalog_page(db, page=1, per_page=4)
    page3 = book_service.get_catalog_page(db, page=3, per_page=4)
    assert len(page1["books"]) == 4 and page1["pagination"]["pages"] == 3
    assert len(page3["books"]) == 2  # trang cuối chỉ còn 2 cuốn
    assert {b.id for b in page1["books"]}.isdisjoint({b.id for b in page3["books"]})


def test_catalog_page_out_of_range_falls_back_to_last_page(db, make_book):
    for i in range(5):
        make_book(f"Sách {i}")
    data = book_service.get_catalog_page(db, page=50, per_page=2)
    assert data["pagination"]["page"] == 3 and len(data["books"]) == 1


def test_catalog_empty_database(db):
    data = book_service.get_catalog_page(db)
    assert data["books"] == [] and data["pagination"]["total"] == 0


# ---------------------------------------------------------------- route
def test_home_page_lists_books_from_database(client, make_book):
    make_book("Đắc nhân tâm", "Dale Carnegie", 86000)
    html = client.get("/").get_data(as_text=True)
    assert "Đắc nhân tâm" in html and "Dale Carnegie" in html and "86.000" in html


def test_home_page_empty_state(client):
    response = client.get("/")
    assert response.status_code == 200 and "chưa có sách" in response.get_data(as_text=True)


def test_home_page_paginates(client, make_book, app):
    app.config["BOOKS_PER_PAGE"] = 2
    for i in range(5):
        make_book(f"Quyển số {i}")
    assert "Quyển số 4" in client.get("/").get_data(as_text=True)  # sách mới nhất ở trang 1
    assert "Quyển số 0" in client.get("/?page=3").get_data(as_text=True)  # sách cũ nhất ở trang cuối
    assert client.get("/?page=abc").status_code == 200  # tham số lạ không gây lỗi


def test_category_page_shows_only_that_category(client, make_category, make_book):
    a, b = make_category("Danh mục A"), make_category("Danh mục B")
    make_book("Sách của A", category=a)
    make_book("Sách của B", category=b)
    html = client.get(f"/category/{a.id}").get_data(as_text=True)
    assert "Sách của A" in html and "Sách của B" not in html


def test_category_page_unknown_id_returns_404(client):
    assert client.get("/category/9999").status_code == 404


def test_category_page_non_numeric_id_returns_404(client):
    assert client.get("/category/abc").status_code == 404


def test_empty_category_shows_message(client, make_category):
    cat = make_category("Trống")
    assert "chưa có sách" in client.get(f"/category/{cat.id}").get_data(as_text=True)
