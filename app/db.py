"""Kết nối SQLite cho BOOKSHOP.

- ``connect``: tạo kết nối độc lập (dùng cho script seed và test).
- ``get_db``: lấy kết nối gắn với request hiện tại (lưu trong ``flask.g``).
- ``init_db``: tạo toàn bộ bảng từ schema.sql.
"""
import os
import sqlite3

from flask import current_app, g

from app.utils.helpers import to_search_key

SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "schema.sql")


def _py_lower(value):
    """Hàm SQL tự đăng ký: đưa chuỗi về chữ thường theo chuẩn Unicode.

    LOWER() và LIKE mặc định của SQLite chỉ không phân biệt hoa/thường với ký tự ASCII,
    nên "Đắc" và "đắc" sẽ bị coi là khác nhau. Hàm này khắc phục để tìm kiếm tiếng Việt đúng.
    """
    if value is None:
        return None
    return to_search_key(value)


def connect(db_path):
    """Mở kết nối SQLite tới ``db_path`` với các thiết lập bắt buộc."""
    directory = os.path.dirname(db_path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row  # cho phép truy cập cột theo tên
    conn.execute("PRAGMA foreign_keys = ON")  # SQLite mặc định KHÔNG kiểm tra khóa ngoại
    conn.create_function("py_lower", 1, _py_lower, deterministic=True)
    return conn


def get_db():
    """Trả về kết nối của request hiện tại; mở mới nếu chưa có."""
    if "db" not in g:
        g.db = connect(current_app.config["DATABASE"])
    return g.db


def close_db(exception=None):
    """Đóng kết nối khi kết thúc request. Giao dịch chưa commit sẽ bị hủy."""
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def init_db(db_path):
    """Tạo các bảng theo schema.sql (an toàn khi chạy lại vì dùng IF NOT EXISTS)."""
    conn = connect(db_path)
    try:
        with open(SCHEMA_PATH, encoding="utf-8") as schema_file:
            conn.executescript(schema_file.read())
        conn.commit()
    finally:
        conn.close()


def init_app(app):
    """Đăng ký hàm đóng kết nối vào vòng đời request."""
    app.teardown_appcontext(close_db)
