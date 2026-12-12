"""Khởi tạo database và nạp dữ liệu mẫu cho BOOKSHOP.

Cách dùng (chạy ở thư mục gốc dự án):
    python scripts/seed_database.py            # tạo bảng + nạp dữ liệu nếu database còn trống
    python scripts/seed_database.py --reset    # xóa sạch dữ liệu cũ rồi nạp lại
    python scripts/seed_database.py --db duong_dan/khac.db
"""
import argparse
import os
import sys

# Cho phép chạy script trực tiếp mà vẫn import được package ``app``.
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
sys.path.insert(0, ROOT)

from app.config import Config  # noqa: E402
from app.db import connect, init_db  # noqa: E402
from app.seed import ADMIN, USER_PASSWORD, seed_database  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description="Khởi tạo database và nạp dữ liệu mẫu BOOKSHOP")
    parser.add_argument("--db", default=Config.DATABASE, help="đường dẫn file SQLite")
    parser.add_argument("--reset", action="store_true", help="xóa dữ liệu cũ trước khi nạp")
    args = parser.parse_args()

    init_db(args.db)
    db = connect(args.db)
    try:
        seeded = seed_database(db, reset=args.reset)
    finally:
        db.close()

    if seeded:
        print(f"Đã nạp dữ liệu mẫu vào {args.db}")
        print(f"  ADMIN: {ADMIN['username']} / {ADMIN['password']}")
        print(f"  USER : user1 ... user5 / {USER_PASSWORD}")
    else:
        print("Database đã có dữ liệu, không nạp thêm. Dùng --reset để nạp lại từ đầu.")


if __name__ == "__main__":
    main()
