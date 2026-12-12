"""Repository người dùng: CHỈ chịu trách nhiệm truy vấn bảng users.

Mọi câu lệnh đều dùng tham số hóa (dấu ?) để chống SQL Injection.
Repository KHÔNG commit; service quyết định khi nào commit/rollback.
"""
from app.models.user import User
from app.utils.helpers import escape_like, to_search_key


def get_by_id(db, user_id):
    """Trả về User theo id, hoặc None nếu không có."""
    row = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return User.from_row(row)


def get_by_username(db, username):
    """Tìm theo username (không phân biệt hoa/thường nhờ COLLATE NOCASE)."""
    row = db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    return User.from_row(row)


def get_by_email(db, email):
    row = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    return User.from_row(row)


def create(db, username, email, password_hash, role="USER", full_name=""):
    """Thêm người dùng mới, trả về id vừa tạo. Có thể ném sqlite3.IntegrityError nếu trùng."""
    cursor = db.execute(
        "INSERT INTO users (username, email, password_hash, role, full_name) VALUES (?, ?, ?, ?, ?)",
        (username, email, password_hash, role, full_name),
    )
    return cursor.lastrowid


def update_session_token(db, user_id, token):
    """Ghi (hoặc xóa khi token=None) mã phiên đăng nhập hiện hành của người dùng."""
    db.execute("UPDATE users SET session_token = ? WHERE id = ?", (token, user_id))


def set_active(db, user_id, is_active):
    db.execute("UPDATE users SET is_active = ? WHERE id = ?", (1 if is_active else 0, user_id))


def _customer_filter(keyword):
    """Ghép điều kiện WHERE cho danh sách khách hàng (role USER, lọc theo từ khóa nếu có)."""
    where = "WHERE role = 'USER'"
    params = []
    if keyword:
        pattern = f"%{escape_like(to_search_key(keyword))}%"
        where += (
            " AND (py_lower(full_name) LIKE ? ESCAPE '\\'"
            " OR py_lower(username) LIKE ? ESCAPE '\\'"
            " OR py_lower(email) LIKE ? ESCAPE '\\')"
        )
        params = [pattern, pattern, pattern]
    return where, params


def search_customers(db, keyword=None, limit=10, offset=0):
    where, params = _customer_filter(keyword)
    rows = db.execute(
        f"SELECT * FROM users {where} ORDER BY id DESC LIMIT ? OFFSET ?",
        (*params, limit, offset),
    ).fetchall()
    return [User.from_row(r) for r in rows]


def count_customers(db, keyword=None):
    where, params = _customer_filter(keyword)
    return db.execute(f"SELECT COUNT(*) FROM users {where}", params).fetchone()[0]
