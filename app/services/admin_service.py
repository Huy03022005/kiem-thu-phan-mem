"""Service khu quản trị: danh mục (UC-10), sách (UC-11), khách hàng (UC-12), đơn hàng (UC-13)."""
import sqlite3

from app.exceptions import ConflictError, NotFoundError, ValidationError
from app.models.order import ALLOWED_TRANSITIONS, STATUS_CANCELLED, STATUS_PENDING, STATUS_SHIPPING
from app.repositories import (
    book_repository,
    category_repository,
    order_repository,
    user_repository,
)
from app.utils import validators
from app.utils.helpers import normalize_text, paginate, parse_int

# ------------------------------------------------------------------ UC-10: danh mục


def list_categories(db):
    return category_repository.get_all(db)


def _clean_category(db, name, description, exclude_id=None):
    """Kiểm tra tên/mô tả danh mục và chống trùng tên. Trả về (name, description) đã chuẩn hóa."""
    name = normalize_text(name)
    description = normalize_text(description)
    if not validators.validate_category_name(name):
        raise ValidationError("Tên danh mục không hợp lệ.", {"name": "Tên danh mục cần 1-100 ký tự."})
    if len(description) > 500:
        raise ValidationError("Mô tả quá dài.", {"description": "Mô tả tối đa 500 ký tự."})
    if category_repository.get_by_name(db, name, exclude_id=exclude_id) is not None:
        raise ConflictError("Tên danh mục đã tồn tại.", {"name": "Tên danh mục đã tồn tại."})
    return name, description


def create_category(db, name, description=""):
    name, description = _clean_category(db, name, description)
    try:
        category_id = category_repository.create(db, name, description)
        db.commit()
    except sqlite3.IntegrityError:
        db.rollback()
        raise ConflictError("Tên danh mục đã tồn tại.", {"name": "Tên danh mục đã tồn tại."})
    return category_repository.get_by_id(db, category_id)


def update_category(db, category_id, name, description=""):
    if category_repository.get_by_id(db, category_id) is None:
        raise NotFoundError("Không tìm thấy danh mục.")
    # exclude_id: cho phép giữ nguyên tên cũ khi chỉ sửa mô tả.
    name, description = _clean_category(db, name, description, exclude_id=category_id)
    category_repository.update(db, category_id, name, description)
    db.commit()
    return category_repository.get_by_id(db, category_id)


def delete_category(db, category_id):
    """Xóa danh mục. Danh mục còn sách thì KHÔNG được xóa (ném ConflictError)."""
    category = category_repository.get_by_id(db, category_id)
    if category is None:
        raise NotFoundError("Không tìm thấy danh mục.")
    if category.book_count > 0:
        raise ConflictError(
            f"Danh mục \"{category.name}\" đang có {category.book_count} cuốn sách, hãy chuyển hoặc xóa sách trước."
        )
    category_repository.delete(db, category_id)
    db.commit()


# ------------------------------------------------------------------ UC-11: sách


def list_books(db, keyword=None, page=1, per_page=10):
    keyword = normalize_text(keyword)
    total = book_repository.count_books(db, keyword=keyword or None)
    pagination = paginate(total, page, per_page)
    books = book_repository.list_books(
        db, keyword=keyword or None, limit=pagination["per_page"], offset=pagination["offset"]
    )
    return {"books": books, "pagination": pagination, "keyword": keyword}


def clean_book_form(db, data):
    """Kiểm tra toàn bộ dữ liệu form sách. Trả về dict đã ép kiểu hoặc ném ValidationError.

    Gom tất cả lỗi vào một dict để người dùng sửa một lần thay vì từng lỗi một.
    """
    errors = {}
    title = normalize_text(data.get("title"))
    author = normalize_text(data.get("author"))
    description = normalize_text(data.get("description"))

    if not validators.validate_book_title(title):
        errors["title"] = "Tiêu đề cần 1-200 ký tự."
    if not validators.validate_author(author):
        errors["author"] = "Tác giả cần 1-100 ký tự."
    if len(description) > 2000:
        errors["description"] = "Mô tả tối đa 2000 ký tự."

    # Giá: form gửi chuỗi nên phải ép sang số nguyên trước, rồi mới kiểm tra miền giá trị.
    price = parse_int(data.get("price"))
    if price is None:
        errors["price"] = "Giá phải là số nguyên."
    elif not validators.validate_book_price(price):
        errors["price"] = "Giá không được âm."

    stock = parse_int(data.get("stock"))
    if stock is None:
        errors["stock"] = "Tồn kho phải là số nguyên."
    elif not validators.validate_stock(stock):
        errors["stock"] = "Tồn kho không được âm."

    category_id = parse_int(data.get("category_id"))
    if category_id is None or category_repository.get_by_id(db, category_id) is None:
        errors["category_id"] = "Vui lòng chọn danh mục hợp lệ."

    if errors:
        raise ValidationError("Dữ liệu sách không hợp lệ.", errors)
    return {
        "title": title,
        "author": author,
        "description": description,
        "price": price,
        "stock": stock,
        "category_id": category_id,
    }


def create_book(db, data, cover_filename=None):
    cleaned = clean_book_form(db, data)
    book_id = book_repository.create(
        db,
        cleaned["title"],
        cleaned["author"],
        cleaned["price"],
        cleaned["stock"],
        cleaned["description"],
        cover_filename or "",
        cleaned["category_id"],
    )
    db.commit()
    return book_repository.get_by_id(db, book_id)


def update_book(db, book_id, data, cover_filename=None):
    if book_repository.get_by_id(db, book_id) is None:
        raise NotFoundError("Không tìm thấy sách.")
    cleaned = clean_book_form(db, data)
    book_repository.update(
        db,
        book_id,
        cleaned["title"],
        cleaned["author"],
        cleaned["price"],
        cleaned["stock"],
        cleaned["description"],
        cleaned["category_id"],
        cover_image=cover_filename,  # None => giữ ảnh bìa cũ
    )
    db.commit()
    return book_repository.get_by_id(db, book_id)


def delete_book(db, book_id):
    if book_repository.get_by_id(db, book_id) is None:
        raise NotFoundError("Không tìm thấy sách.")
    book_repository.delete(db, book_id)
    db.commit()


# ------------------------------------------------------------------ UC-12: khách hàng


def list_customers(db, keyword=None, page=1, per_page=10):
    """Danh sách khách hàng dạng dict công khai (không có mật khẩu/ token phiên)."""
    keyword = normalize_text(keyword)
    total = user_repository.count_customers(db, keyword or None)
    pagination = paginate(total, page, per_page)
    users = user_repository.search_customers(
        db, keyword or None, limit=pagination["per_page"], offset=pagination["offset"]
    )
    return {
        "customers": [u.to_public_dict() for u in users],
        "pagination": pagination,
        "keyword": keyword,
    }


# ------------------------------------------------------------------ UC-13: đơn hàng


def list_orders(db, status=None, page=1, per_page=10):
    status = normalize_text(status).upper() or None
    # Trạng thái lọc lạ (do người dùng sửa URL) bị bỏ qua thay vì gây lỗi.
    if status is not None and not validators.validate_order_status(status):
        status = None
    total = order_repository.count_all(db, status)
    pagination = paginate(total, page, per_page)
    orders = order_repository.list_all(
        db, status, limit=pagination["per_page"], offset=pagination["offset"]
    )
    return {"orders": orders, "pagination": pagination, "status": status}


def get_order_detail(db, order_id):
    order = order_repository.get_by_id(db, order_id)
    if order is None:
        raise NotFoundError("Không tìm thấy đơn hàng.")
    order.items = order_repository.get_items(db, order_id)
    return order


def _restock_items(db, order_id):
    """Hoàn lại tồn kho cho các sách trong đơn (bỏ qua sách đã bị xóa khỏi hệ thống)."""
    for item in order_repository.get_items(db, order_id):
        if item.book_id is not None:
            book_repository.increase_stock(db, item.book_id, item.quantity)


def update_order_status(db, order_id, new_status):
    """Đổi trạng thái đơn theo bảng ALLOWED_TRANSITIONS; hủy đơn sẽ hoàn lại tồn kho."""
    new_status = normalize_text(new_status).upper()
    # Bước 1: trạng thái phải là một trong 4 giá trị hợp lệ.
    if not validators.validate_order_status(new_status):
        raise ValidationError("Trạng thái đơn hàng không hợp lệ.", {"status": "Trạng thái không hợp lệ."})
    # Bước 2: đơn phải tồn tại.
    order = order_repository.get_by_id(db, order_id)
    if order is None:
        raise NotFoundError("Không tìm thấy đơn hàng.")
    # Bước 3: chỉ cho phép các bước chuyển hợp lệ (đơn đã COMPLETED/CANCELLED là trạng thái cuối).
    if new_status not in ALLOWED_TRANSITIONS[order.status]:
        raise ConflictError(f"Không thể chuyển đơn từ {order.status} sang {new_status}.")
    # Bước 4: hoàn kho và đổi trạng thái trong cùng một giao dịch để dữ liệu luôn nhất quán.
    try:
        if new_status == STATUS_CANCELLED:
            _restock_items(db, order_id)
        order_repository.update_status(db, order_id, new_status)
        db.commit()
    except BaseException:
        db.rollback()
        raise
    return order_repository.get_by_id(db, order_id)


def delete_order(db, order_id):
    """Xóa đơn hàng. Đơn còn đang hoạt động (PENDING/SHIPPING) được hoàn kho trước khi xóa."""
    order = order_repository.get_by_id(db, order_id)
    if order is None:
        raise NotFoundError("Không tìm thấy đơn hàng.")
    try:
        if order.status in (STATUS_PENDING, STATUS_SHIPPING):
            _restock_items(db, order_id)
        order_repository.delete(db, order_id)
        db.commit()
    except BaseException:
        db.rollback()
        raise
