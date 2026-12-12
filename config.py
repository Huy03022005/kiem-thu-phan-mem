"""File cấu hình ở thư mục gốc.

Toàn bộ cấu hình thật nằm trong app/config.py. File này chỉ re-export lại để
các script hoặc người dùng có thể viết ngắn gọn: ``from config import Config``.
"""
from app.config import (  # noqa: F401  (re-export có chủ đích)
    Config,
    DevelopmentConfig,
    TestingConfig,
    ProductionConfig,
)
