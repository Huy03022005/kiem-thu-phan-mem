"""Kiểm tra đột biến (mutation check) thủ công: chứng minh test thật sự phát hiện được lỗi logic.

Cách hoạt động: sao chép dự án sang thư mục tạm, cố ý làm hỏng MỘT dòng code nghiệp vụ,
chạy pytest trên bản sao đó. Nếu test FAIL nghĩa là lỗi đã bị phát hiện ("đột biến bị tiêu diệt").
Dự án gốc KHÔNG bị chỉnh sửa.

Chạy: python scripts/mutation_check.py
"""
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))

# (mô tả lỗi cố ý, file, đoạn code gốc, đoạn code bị làm hỏng)
MUTANTS = [
    ("Doanh thu tính cả đơn chưa hoàn thành", "app/repositories/order_repository.py", "WHERE status = 'COMPLETED'", "WHERE status != 'CANCELLED'"),
    ("Trừ kho không kiểm tra còn đủ hàng", "app/repositories/book_repository.py", "WHERE id = ? AND stock >= ?\",", "WHERE id = ?\","),
    ("Bỏ kiểm tra quyền sở hữu đơn hàng", "app/services/order_service.py", "if order.user_id != user.id:", "if False:"),
    ("USER vào được khu quản trị", "app/utils/decorators.py", "if not g.current_user.is_admin:", "if False:"),
    ("Cho phép tự đăng ký ADMIN", "app/services/auth_service.py", 'if requested_role and normalize_text(requested_role).upper() != "USER":', "if False:"),
    ("Chấp nhận số lượng bằng 0", "app/utils/validators.py", "if quantity < 1:", "if quantity < 0:"),
    ("Huỷ đơn không hoàn lại tồn kho", "app/services/admin_service.py", "if new_status == STATUS_CANCELLED:", "if False:"),
    ("Đăng xuất không huỷ token phiên", "app/services/auth_service.py", "user_repository.update_session_token(db, user_id, None)", "pass"),
    ("Tìm kiếm không escape ký tự %", "app/repositories/book_repository.py", "escape_like(to_search_key(keyword))", "to_search_key(keyword)"),
    ("Không rollback khi lỗi lúc tạo đơn", "app/services/order_service.py", "        db.rollback()\n        raise\n\n\ndef get_user_orders", "        raise\n\n\ndef get_user_orders"),
]


def run_mutant(description, rel_path, old, new):
    work = tempfile.mkdtemp(prefix="bookshop_mut_")
    try:
        project = os.path.join(work, "p")
        shutil.copytree(ROOT, project, ignore=shutil.ignore_patterns("venv", ".venv", "__pycache__", ".pytest_cache", "htmlcov", ".coverage", "*.db"))
        target = os.path.join(project, rel_path)
        with open(target, encoding="utf-8") as f:
            source = f.read()
        if old not in source:
            return "BỎ QUA (không tìm thấy đoạn code gốc, hãy cập nhật MUTANTS)"
        with open(target, "w", encoding="utf-8") as f:
            f.write(source.replace(old, new, 1))
        result = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider"], cwd=project, capture_output=True, text=True)
        return "ĐÃ PHÁT HIỆN (test fail)" if result.returncode != 0 else "KHÔNG PHÁT HIỆN - cần bổ sung test!"
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main():
    survived = 0
    for description, rel_path, old, new in MUTANTS:
        outcome = run_mutant(description, rel_path, old, new)
        survived += outcome.startswith("KHÔNG")
        print(f"- {description}: {outcome}")
    print(f"\nTổng: {len(MUTANTS)} đột biến, {survived} đột biến không bị phát hiện.")
    return 1 if survived else 0


if __name__ == "__main__":
    sys.exit(main())
