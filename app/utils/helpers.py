"""Các hàm tiện ích dùng chung: chuẩn hóa chuỗi, phân trang, định dạng tiền, lưu ảnh..."""
import math
import os
import unicodedata
import uuid

from werkzeug.utils import secure_filename

from app.exceptions import ValidationError

ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}


def normalize_text(value):
    """Cắt khoảng trắng đầu/cuối. Trả về chuỗi rỗng nếu value là None."""
    if value is None:
        return ""
    return str(value).strip()


def to_search_key(text):
    """Chuẩn hóa chuỗi để so sánh: Unicode NFC + chữ thường.

    NFC cần thiết vì tiếng Việt có thể được gõ ở dạng tổ hợp (NFD) hoặc dựng sẵn (NFC).
    """
    return unicodedata.normalize("NFC", str(text)).lower()


def parse_int(value, default=None):
    """Chuyển value sang int; trả về ``default`` nếu không chuyển được (không ném lỗi)."""
    if value is None or isinstance(value, bool):
        return default
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return default


def escape_like(keyword):
    """Escape ký tự đặc biệt của LIKE (\\, %, _) để người dùng không điều khiển được mẫu tìm kiếm."""
    return keyword.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def paginate(total, page, per_page):
    """Tính thông tin phân trang.

    Trả về dict gồm page, per_page, total, pages, offset, has_prev, has_next...
    Trang không hợp lệ (<1, không phải số) về trang 1; trang vượt quá cuối về trang cuối.
    """
    if per_page < 1:
        per_page = 1
    pages = max(1, math.ceil(total / per_page))
    if not isinstance(page, int) or page < 1:
        page = 1
    elif page > pages:
        page = pages
    return {
        "page": page,
        "per_page": per_page,
        "total": total,
        "pages": pages,
        "offset": (page - 1) * per_page,
        "has_prev": page > 1,
        "has_next": page < pages,
        "prev_page": page - 1,
        "next_page": page + 1,
    }


def format_vnd(amount):
    """Định dạng số tiền kiểu Việt Nam: 125000 -> '125.000 ₫'."""
    try:
        return f"{int(amount):,}".replace(",", ".") + " ₫"
    except (TypeError, ValueError):
        return "0 ₫"


def is_safe_redirect_target(target):
    """Chỉ cho phép chuyển hướng tới đường dẫn nội bộ (chống open redirect)."""
    if not target or not isinstance(target, str):
        return False
    if not target.startswith("/"):
        return False  # có scheme hoặc tên miền khác
    if target.startswith("//") or "\\" in target:
        return False  # //evil.com hoặc /\evil.com được trình duyệt hiểu là URL ngoài
    return True


def allowed_image(filename):
    """True nếu tên file có đuôi ảnh được phép."""
    if not filename or "." not in filename:
        return False
    return filename.rsplit(".", 1)[1].lower() in ALLOWED_IMAGE_EXTENSIONS


def save_cover_image(file_storage, upload_folder):
    """Lưu ảnh bìa do admin tải lên và trả về tên file đã lưu.

    - Không có file (None hoặc tên rỗng): trả về None (giữ nguyên ảnh cũ).
    - Đuôi file không được phép: ném ValidationError.
    - Tên file được thay bằng UUID để tránh trùng và tránh ký tự nguy hiểm.
    """
    if file_storage is None or not getattr(file_storage, "filename", ""):
        return None
    original = secure_filename(file_storage.filename)
    if not allowed_image(original):
        raise ValidationError(
            "Ảnh bìa không hợp lệ", {"cover": "Chỉ chấp nhận ảnh png, jpg, jpeg, gif hoặc webp."}
        )
    extension = original.rsplit(".", 1)[1].lower()
    os.makedirs(upload_folder, exist_ok=True)
    filename = f"{uuid.uuid4().hex}.{extension}"
    file_storage.save(os.path.join(upload_folder, filename))
    return filename
