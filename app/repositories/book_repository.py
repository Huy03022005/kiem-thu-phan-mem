"""Repository sách: truy vấn bảng books (JOIN categories để lấy tên danh mục)."""
from app.models.book import Book
from app.utils.helpers import escape_like, to_search_key

_SELECT = (
    "SELECT b.*, c.name AS category_name FROM books b "
    "JOIN categories c ON c.id = b.category_id"
)


def _build_filter(category_id=None, keyword=None):
    """Ghép mệnh đề WHERE từ các bộ lọc tùy chọn; luôn trả về (sql, params) tham số hóa."""
    conditions = []
    params = []
    if category_id is not None:
        conditions.append("b.category_id = ?")
        params.append(category_id)
    if keyword:
        # Từ khóa được đưa vào THAM SỐ, không nối vào chuỗi SQL => không thể SQL Injection.
        pattern = f"%{escape_like(to_search_key(keyword))}%"
        conditions.append(
            "(py_lower(b.title) LIKE ? ESCAPE '\\' OR py_lower(b.author) LIKE ? ESCAPE '\\')"
        )
        params.extend([pattern, pattern])
    where = (" WHERE " + " AND ".join(conditions)) if conditions else ""
    return where, params


def list_books(db, category_id=None, keyword=None, limit=8, offset=0):
    """Sách mới nhất trước (id giảm dần), có lọc và phân trang."""
    where, params = _build_filter(category_id, keyword)
    rows = db.execute(
        f"{_SELECT}{where} ORDER BY b.id DESC LIMIT ? OFFSET ?", (*params, limit, offset)
    ).fetchall()
    return [Book.from_row(r) for r in rows]


def count_books(db, category_id=None, keyword=None):
    where, params = _build_filter(category_id, keyword)
    return db.execute(
        f"SELECT COUNT(*) FROM books b{where}", params
    ).fetchone()[0]


def get_by_id(db, book_id):
    row = db.execute(f"{_SELECT} WHERE b.id = ?", (book_id,)).fetchone()
    return Book.from_row(row)


def list_related(db, book_id, category_id, limit=4):
    """Sách cùng thể loại, loại trừ chính cuốn đang xem."""
    rows = db.execute(
        f"{_SELECT} WHERE b.category_id = ? AND b.id != ? ORDER BY b.id DESC LIMIT ?",
        (category_id, book_id, limit),
    ).fetchall()
    return [Book.from_row(r) for r in rows]


def create(db, title, author, price, stock, description, cover_image, category_id):
    cursor = db.execute(
        "INSERT INTO books (title, author, price, stock, description, cover_image, category_id) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (title, author, price, stock, description, cover_image, category_id),
    )
    return cursor.lastrowid


def update(db, book_id, title, author, price, stock, description, category_id, cover_image=None):
    """Cập nhật sách. ``cover_image=None`` nghĩa là giữ nguyên ảnh bìa hiện tại."""
    cursor = db.execute(
        "UPDATE books SET title = ?, author = ?, price = ?, stock = ?, description = ?, "
        "category_id = ?, cover_image = COALESCE(?, cover_image) WHERE id = ?",
        (title, author, price, stock, description, category_id, cover_image, book_id),
    )
    return cursor.rowcount


def delete(db, book_id):
    cursor = db.execute("DELETE FROM books WHERE id = ?", (book_id,))
    return cursor.rowcount


def decrease_stock(db, book_id, quantity):
    """Trừ tồn kho nguyên tử: chỉ trừ khi còn đủ hàng. Trả về True nếu trừ thành công."""
    cursor = db.execute(
        "UPDATE books SET stock = stock - ? WHERE id = ? AND stock >= ?",
        (quantity, book_id, quantity),
    )
    return cursor.rowcount == 1


def increase_stock(db, book_id, quantity):
    """Hoàn lại tồn kho (khi hủy/xóa đơn). Trả về True nếu sách còn tồn tại."""
    cursor = db.execute(
        "UPDATE books SET stock = stock + ? WHERE id = ?", (quantity, book_id)
    )
    return cursor.rowcount == 1


def count_all(db):
    return db.execute("SELECT COUNT(*) FROM books").fetchone()[0]
