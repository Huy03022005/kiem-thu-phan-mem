"""Hàm hỗ trợ dùng chung cho các model."""


def row_get(row, key, default=None):
    """Đọc cột ``key`` của sqlite3.Row; trả về ``default`` nếu câu truy vấn không có cột đó."""
    try:
        return row[key]
    except (IndexError, KeyError):
        return default
