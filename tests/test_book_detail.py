"""UC-06: Xem chi tiết sách (kèm sách cùng thể loại, xử lý ID không tồn tại)."""
import pytest

from app.exceptions import NotFoundError
from app.services import book_service


def test_detail_returns_book_and_related_from_same_category(db, make_category, make_book):
    cat, other = make_category("Văn học"), make_category("Kinh tế")
    main = make_book("Sách chính", category=cat)
    same = make_book("Cùng thể loại", category=cat)
    make_book("Khác thể loại", category=other)
    data = book_service.get_book_detail(db, main.id)
    assert data["book"].category_name == "Văn học"
    assert [b.id for b in data["related"]] == [same.id]  # không gồm chính nó, không gồm danh mục khác


def test_detail_related_limit(db, make_category, make_book):
    cat = make_category("Văn học")
    main = make_book("Chính", category=cat)
    for i in range(6):
        make_book(f"Liên quan {i}", category=cat)
    assert len(book_service.get_book_detail(db, main.id, related_limit=4)["related"]) == 4


def test_detail_unknown_id_raises_not_found(db):
    with pytest.raises(NotFoundError):
        book_service.get_book_detail(db, 12345)


def test_detail_page_shows_all_information(client, make_book):
    book = make_book("Nhà giả kim", "Paulo Coelho", 79000, 7, description="Hành trình theo đuổi ước mơ")
    html = client.get(f"/book/{book.id}").get_data(as_text=True)
    for expected in ("Nhà giả kim", "Paulo Coelho", "79.000", "Còn 7 cuốn", "Hành trình theo đuổi ước mơ", "/cart/add"):
        assert expected in html


def test_detail_page_out_of_stock_disables_purchase(client, make_book):
    book = make_book("Hết hàng", stock=0)
    html = client.get(f"/book/{book.id}").get_data(as_text=True)
    assert "Hết hàng" in html and "/cart/add" not in html


def test_detail_page_without_description_uses_placeholder(client, make_book):
    book = make_book("Không mô tả", description="")
    assert "chưa có phần giới thiệu" in client.get(f"/book/{book.id}").get_data(as_text=True)


def test_detail_page_unknown_id_returns_404(client):
    assert client.get("/book/99999").status_code == 404


def test_detail_page_non_numeric_id_returns_404(client):
    assert client.get("/book/abc").status_code == 404


def test_detail_page_escapes_html_in_description(client, make_book):
    book = make_book("XSS", description="<script>alert('x')</script>")
    assert "<script>alert('x')</script>" not in client.get(f"/book/{book.id}").get_data(as_text=True)
