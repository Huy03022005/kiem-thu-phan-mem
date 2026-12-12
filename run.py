"""Điểm khởi động ứng dụng BOOKSHOP: ``python run.py``."""
import os

from app import create_app
from app.config import DevelopmentConfig
from app.db import init_db

application = create_app(DevelopmentConfig)

if __name__ == "__main__":
    # Lần chạy đầu tiên chưa có file database thì tạo bảng rỗng; dữ liệu mẫu nạp bằng scripts/seed_database.py.
    if not os.path.exists(application.config["DATABASE"]):
        init_db(application.config["DATABASE"])
        print("Đã tạo database trống. Chạy 'python scripts/seed_database.py' để nạp dữ liệu mẫu.")
    application.run(host="127.0.0.1", port=5000, debug=True)
