"""UC-05: Tìm kiếm sách (tiêu đề/tác giả, tiếng Việt có dấu, không phân biệt hoa thường, chống SQL Injection).

Hàm kiểm thử chính: book_service.search_books, book_repository._build_filter, helpers.escape_like.
"""
import unicodedata

import pytest

from app.repositories import book_repository
from app.services import book_service
from app.utils.helpers import escape_like


@pytest.fixture
def library(make_book):
    """Bộ sách nhỏ có tiếng Việt có dấu để các test tìm kiếm dùng chung."""
    return {
        "dacnhantam": make_book("Đắc nhân tâm", "Dale Carnegie"),
        "nhagiakim": make_book("Nhà giả kim", "Paulo Coelho"),
        "matbiec": make_book("Mắt biếc", "Nguyễn Nhật Ánh"),
        "percent": make_book("Giảm 50% chi phí", "Tác giả X"),
    }


def titles(result):
    return {b.title for b in result["books"]}


def test_search_by_title(db, library):
    assert titles(book_service.search_books(db, "giả kim")) == {"Nhà giả kim"}


def test_search_by_author(db, library):
    assert titles(book_service.search_books(db, "Carnegie")) == {"Đắc nhân tâm"}


@pytest.mark.parametrize("keyword", ["nhà giả kim", "NHÀ GIẢ KIM", "Nhà Giả Kim", "nHà GiẢ kIm"])
def test_search_is_case_insensitive_for_vietnamese(db, library, keyword):
    assert titles(book_service.search_books(db, keyword)) == {"Nhà giả kim"}


@pytest.mark.parametrize("keyword", ["đắc", "ĐẮC", "Đắc nhân"])
def test_search_handles_d_with_stroke(db, library, keyword):
    """Chữ Đ/đ: LOWER() mặc định của SQLite không gộp được, hàm py_lower phải xử lý."""
    assert titles(book_service.search_books(db, keyword)) == {"Đắc nhân tâm"}


def test_search_accepts_decomposed_unicode_input(db, library):
    nfd_keyword = unicodedata.normalize("NFD", "Nguyễn Nhật Ánh")  # dạng tổ hợp dấu
    assert titles(book_service.search_books(db, nfd_keyword)) == {"Mắt biếc"}


def test_search_trims_keyword(db, library):
    assert titles(book_service.search_books(db, "   mắt biếc  ")) == {"Mắt biếc"}


@pytest.mark.parametrize("keyword", ["", "   ", None])
def test_search_empty_keyword_branch_skips_database(db, library, keyword):
    result = book_service.search_books(db, keyword)
    assert result["is_empty_keyword"] is True and result["books"] == []


def test_search_no_results(db, library):
    result = book_service.search_books(db, "không có cuốn này")
    assert result["books"] == [] and result["pagination"]["total"] == 0 and result["is_empty_keyword"] is False


@pytest.mark.parametrize("payload", ["' OR '1'='1", "'; DROP TABLE books; --", '" OR 1=1 --', "' UNION SELECT * FROM users --"])
def test_search_sql_injection_is_treated_as_plain_text(db, library, payload):
    result = book_service.search_books(db, payload)
    assert result["books"] == []  # không khớp tiêu đề nào, và quan trọng: không trả về toàn bộ bảng
    assert db.execute("SELECT COUNT(*) FROM books").fetchone()[0] == 4  # bảng books còn nguyên


def test_search_percent_is_literal_not_wildcard(db, library):
    """Ký tự % do người dùng nhập phải được escape, không biến thành 'khớp mọi thứ'."""
    assert titles(book_service.search_books(db, "%")) == {"Giảm 50% chi phí"}


def test_search_underscore_is_literal(db, library):
    assert book_service.search_books(db, "_")["books"] == []


@pytest.mark.parametrize("raw, expected", [("abc", "abc"), ("50%", "50\\%"), ("a_b", "a\\_b"), ("a\\b", "a\\\\b")])
def test_escape_like(raw, expected):
    assert escape_like(raw) == expected


def test_search_very_long_keyword_is_truncated_without_error(db, library):
    assert book_service.search_books(db, "a" * 500)["keyword"] == "a" * book_service.MAX_KEYWORD_LENGTH


def test_search_pagination(db, make_book):
    for i in range(5):
        make_book(f"Python phần {i}")
    result = book_service.search_books(db, "python", page=2, per_page=2)
    assert len(result["books"]) == 2 and result["pagination"]["pages"] == 3


def test_build_filter_combines_category_and_keyword():
    where, params = book_repository._build_filter(category_id=3, keyword="Abc")
    assert where.count("?") == len(params) == 3  # 1 tham số danh mục + 2 tham số tìm kiếm
    assert "Abc" not in where  # từ khóa không bao giờ được nối thẳng vào câu SQL


def test_build_filter_without_conditions_is_empty():
    assert book_repository._build_filter() == ("", [])


# ---------------------------------------------------------------- route
def test_search_route_shows_results(client, library):
    html = client.get("/search", query_string={"keyword": "đắc nhân"}).get_data(as_text=True)
    assert "Đắc nhân tâm" in html and "Nhà giả kim" not in html


def test_search_route_without_keyword_prompts_user(client):
    response = client.get("/search")
    assert response.status_code == 200 and "Nhập tên sách" in response.get_data(as_text=True)


def test_search_route_no_results_message(client, library):
    assert "Không có sách nào khớp" in client.get("/search?keyword=zzzz").get_data(as_text=True)


def test_search_route_escapes_html_in_keyword(client):
    html = client.get("/search", query_string={"keyword": "<script>alert(1)</script>"}).get_data(as_text=True)
    assert "<script>alert(1)</script>" not in html  # chống XSS phản xạ
