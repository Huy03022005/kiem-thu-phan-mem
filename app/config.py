"""Cấu hình ứng dụng BOOKSHOP.

Mỗi môi trường (development, testing, production) có một lớp cấu hình riêng.
Môi trường test dùng database tách biệt để KHÔNG bao giờ chạm vào dữ liệu thật.
"""
import os

# Thư mục gốc của dự án (cha của thư mục app/).
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))


class Config:
    """Cấu hình mặc định dùng chung."""

    # Khóa bí mật dùng để ký session và CSRF token. Production phải đặt qua biến môi trường.
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-doi-khi-trien-khai")
    # Đường dẫn file SQLite (database development).
    DATABASE = os.path.join(BASE_DIR, "instance", "bookshop.db")
    # Nơi lưu ảnh bìa do admin tải lên.
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "app", "static", "uploads")
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024  # giới hạn 2 MB cho mỗi request tải ảnh
    BOOKS_PER_PAGE = 8  # số sách mỗi trang phía khách hàng
    ADMIN_PER_PAGE = 10  # số dòng mỗi trang trong khu quản trị
    WTF_CSRF_ENABLED = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"


class DevelopmentConfig(Config):
    DEBUG = True


class TestingConfig(Config):
    """Cấu hình khi chạy pytest: tắt CSRF mặc định, database nằm trong thư mục tạm."""

    TESTING = True
    WTF_CSRF_ENABLED = False
    # Giá trị này luôn bị fixture trong tests/conftest.py ghi đè bằng file tạm riêng cho từng test.
    DATABASE = os.path.join(BASE_DIR, "instance", "bookshop_test.db")


class ProductionConfig(Config):
    DEBUG = False
    SESSION_COOKIE_SECURE = True
