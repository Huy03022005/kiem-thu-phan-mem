"""Service duyệt sách: trang chủ/danh mục (UC-04), tìm kiếm (UC-05), chi tiết (UC-06)."""
from app.exceptions import NotFoundError
from app.repositories import book_repository, category_repository
from app.utils.helpers import normalize_text, paginate

MAX_KEYWORD_LENGTH = 100


def get_catalog_page(db, category_id=None, page=1, per_page=8):
    """Danh sách sách mới nhất, tùy chọn lọc theo danh mục, có phân trang.

    Ném NotFoundError nếu ``category_id`` được truyền nhưng không tồn tại.
    """
    category = None
    if category_id is not None:
        category = category_repository.get_by_id(db, category_id)
        if category is None:
            raise NotFoundError("Danh mục không tồn tại.")

    total = book_repository.count_books(db, category_id=category_id)
    pagination = paginate(total, page, per_page)
    books = book_repository.list_books(
        db, category_id=category_id, limit=pagination["per_page"], offset=pagination["offset"]
    )
    return {"books": books, "category": category, "pagination": pagination}


def search_books(db, keyword, page=1, per_page=8):
    """Tìm sách theo tiêu đề hoặc tác giả.

    Từ khóa rỗng không phải lỗi: trả về kết quả trống kèm cờ ``is_empty_keyword``
    để giao diện nhắc người dùng nhập từ khóa.
    """
    keyword = normalize_text(keyword)
    # Nhánh 1: từ khóa rỗng/chỉ có khoảng trắng => không truy vấn database.
    if not keyword:
        return {
            "keyword": "",
            "books": [],
            "pagination": paginate(0, 1, per_page),
            "is_empty_keyword": True,
        }
    # Nhánh 2: cắt từ khóa quá dài để tránh truy vấn nặng.
    keyword = keyword[:MAX_KEYWORD_LENGTH]
    total = book_repository.count_books(db, keyword=keyword)
    pagination = paginate(total, page, per_page)
    books = book_repository.list_books(
        db, keyword=keyword, limit=pagination["per_page"], offset=pagination["offset"]
    )
    return {"keyword": keyword, "books": books, "pagination": pagination, "is_empty_keyword": False}


def get_book_detail(db, book_id, related_limit=4):
    """Chi tiết một cuốn sách kèm các sách cùng thể loại. Ném NotFoundError nếu không có."""
    book = book_repository.get_by_id(db, book_id)
    if book is None:
        raise NotFoundError("Không tìm thấy cuốn sách này.")
    related = book_repository.list_related(db, book.id, book.category_id, limit=related_limit)
    return {"book": book, "related": related}
