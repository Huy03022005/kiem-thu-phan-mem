"""Repository danh mục: truy vấn bảng categories."""
from app.models.category import Category
from app.utils.helpers import to_search_key


def get_all(db):
    """Danh sách mọi danh mục kèm số sách trong từng danh mục, sắp theo tên."""
    rows = db.execute(
        "SELECT c.*, COUNT(b.id) AS book_count FROM categories c "
        "LEFT JOIN books b ON b.category_id = c.id "
        "GROUP BY c.id ORDER BY py_lower(c.name)"
    ).fetchall()
    return [Category.from_row(r) for r in rows]


def get_by_id(db, category_id):
    row = db.execute(
        "SELECT c.*, (SELECT COUNT(*) FROM books WHERE category_id = c.id) AS book_count "
        "FROM categories c WHERE c.id = ?",
        (category_id,),
    ).fetchone()
    return Category.from_row(row)


def get_by_name(db, name, exclude_id=None):
    """Tìm danh mục theo tên, không phân biệt hoa/thường (kể cả tiếng Việt có dấu).

    ``exclude_id`` dùng khi sửa: bỏ qua chính danh mục đang sửa để không báo trùng với chính nó.
    """
    sql = "SELECT * FROM categories WHERE py_lower(name) = ?"
    params = [to_search_key(name.strip())]
    if exclude_id is not None:
        sql += " AND id != ?"
        params.append(exclude_id)
    return Category.from_row(db.execute(sql, params).fetchone())


def create(db, name, description=""):
    cursor = db.execute(
        "INSERT INTO categories (name, description) VALUES (?, ?)", (name, description)
    )
    return cursor.lastrowid


def update(db, category_id, name, description):
    cursor = db.execute(
        "UPDATE categories SET name = ?, description = ? WHERE id = ?",
        (name, description, category_id),
    )
    return cursor.rowcount


def delete(db, category_id):
    cursor = db.execute("DELETE FROM categories WHERE id = ?", (category_id,))
    return cursor.rowcount
