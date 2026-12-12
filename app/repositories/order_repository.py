"""Repository đơn hàng: truy vấn bảng orders và order_items."""
from app.models.order import Order
from app.models.order_item import OrderItem

_SELECT = (
    "SELECT o.*, u.username AS username, "
    "COALESCE(NULLIF(u.full_name, ''), u.username) AS customer_name "
    "FROM orders o JOIN users u ON u.id = o.user_id"
)


def create_order(db, user_id, receiver_name, phone, address, total_amount, status="PENDING", created_at=None):
    """Thêm đơn hàng, trả về id. ``created_at=None`` để DB dùng thời điểm hiện tại."""
    if created_at is None:
        cursor = db.execute(
            "INSERT INTO orders (user_id, receiver_name, phone, address, total_amount, status) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, receiver_name, phone, address, total_amount, status),
        )
    else:
        cursor = db.execute(
            "INSERT INTO orders (user_id, receiver_name, phone, address, total_amount, status, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user_id, receiver_name, phone, address, total_amount, status, created_at),
        )
    return cursor.lastrowid


def add_item(db, order_id, book_id, book_title, unit_price, quantity):
    cursor = db.execute(
        "INSERT INTO order_items (order_id, book_id, book_title, unit_price, quantity) "
        "VALUES (?, ?, ?, ?, ?)",
        (order_id, book_id, book_title, unit_price, quantity),
    )
    return cursor.lastrowid


def get_by_id(db, order_id):
    return Order.from_row(db.execute(f"{_SELECT} WHERE o.id = ?", (order_id,)).fetchone())


def get_items(db, order_id):
    rows = db.execute(
        "SELECT * FROM order_items WHERE order_id = ? ORDER BY id", (order_id,)
    ).fetchall()
    return [OrderItem.from_row(r) for r in rows]


def list_by_user(db, user_id, limit=10, offset=0):
    rows = db.execute(
        f"{_SELECT} WHERE o.user_id = ? ORDER BY o.id DESC LIMIT ? OFFSET ?",
        (user_id, limit, offset),
    ).fetchall()
    return [Order.from_row(r) for r in rows]


def count_by_user(db, user_id):
    return db.execute("SELECT COUNT(*) FROM orders WHERE user_id = ?", (user_id,)).fetchone()[0]


def list_all(db, status=None, limit=10, offset=0):
    """Mọi đơn hàng (cho admin), có thể lọc theo trạng thái."""
    if status:
        rows = db.execute(
            f"{_SELECT} WHERE o.status = ? ORDER BY o.id DESC LIMIT ? OFFSET ?",
            (status, limit, offset),
        ).fetchall()
    else:
        rows = db.execute(
            f"{_SELECT} ORDER BY o.id DESC LIMIT ? OFFSET ?", (limit, offset)
        ).fetchall()
    return [Order.from_row(r) for r in rows]


def count_all(db, status=None):
    if status:
        return db.execute("SELECT COUNT(*) FROM orders WHERE status = ?", (status,)).fetchone()[0]
    return db.execute("SELECT COUNT(*) FROM orders").fetchone()[0]


def update_status(db, order_id, status):
    cursor = db.execute("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))
    return cursor.rowcount


def delete(db, order_id):
    """Xóa đơn hàng; các dòng order_items bị xóa theo nhờ ON DELETE CASCADE."""
    cursor = db.execute("DELETE FROM orders WHERE id = ?", (order_id,))
    return cursor.rowcount


def sum_completed_revenue(db):
    """Doanh thu thực tế = tổng tiền các đơn COMPLETED (không tính PENDING/SHIPPING/CANCELLED)."""
    return db.execute(
        "SELECT COALESCE(SUM(total_amount), 0) FROM orders WHERE status = 'COMPLETED'"
    ).fetchone()[0]


def count_by_status(db):
    """Trả về dict {trạng_thái: số_đơn} cho mọi trạng thái có đơn."""
    rows = db.execute("SELECT status, COUNT(*) AS n FROM orders GROUP BY status").fetchall()
    return {r["status"]: r["n"] for r in rows}


def list_for_export(db):
    """Toàn bộ đơn hàng (mới nhất trước) để xuất Excel."""
    rows = db.execute(f"{_SELECT} ORDER BY o.id DESC").fetchall()
    return [Order.from_row(r) for r in rows]
