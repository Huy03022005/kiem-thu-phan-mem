"""Service đặt hàng (UC-08) và lịch sử đơn hàng (UC-09)."""
from app.exceptions import (
    InsufficientStockError,
    NotFoundError,
    PermissionDeniedError,
    ValidationError,
)
from app.repositories import book_repository, order_repository
from app.utils import validators
from app.utils.helpers import normalize_text, paginate


def validate_checkout_info(receiver_name, phone, address):
    """Kiểm tra thông tin giao hàng. Trả về dict đã chuẩn hóa hoặc ném ValidationError."""
    receiver_name = normalize_text(receiver_name)
    phone = normalize_text(phone)
    address = normalize_text(address)
    errors = {}
    if not validators.validate_receiver_name(receiver_name):
        errors["receiver_name"] = "Họ tên người nhận cần 2-100 ký tự."
    if not validators.validate_phone(phone):
        errors["phone"] = "Số điện thoại không hợp lệ (ví dụ 0912345678)."
    if not validators.validate_address(address):
        errors["address"] = "Địa chỉ giao hàng cần 5-255 ký tự."
    if errors:
        raise ValidationError("Thông tin giao hàng không hợp lệ.", errors)
    return {"receiver_name": receiver_name, "phone": phone.replace(" ", ""), "address": address}


def create_order(db, user_id, cart, receiver_name, phone, address):
    """Tạo đơn hàng PENDING từ giỏ hàng và trả về id đơn.

    Toàn bộ thao tác nằm trong MỘT giao dịch: kiểm tra tồn kho, tạo đơn, ghi chi tiết, trừ kho.
    Nếu bất kỳ bước nào lỗi thì rollback, đảm bảo không có đơn "nửa vời" và kho không bị trừ sai.
    """
    # Bước 1: kiểm tra thông tin giao hàng (chưa cần database).
    info = validate_checkout_info(receiver_name, phone, address)
    # Bước 2: giỏ hàng không được rỗng.
    if not cart:
        raise ValidationError("Giỏ hàng đang trống.", {"cart": "Giỏ hàng đang trống."})

    # Bước 3: mở giao dịch NGAY (BEGIN IMMEDIATE) trước khi đọc tồn kho, để không ai khác
    # chen vào sửa tồn kho giữa lúc ta kiểm tra và lúc ta trừ.
    if not db.in_transaction:
        db.execute("BEGIN IMMEDIATE")
    try:
        lines = []
        total = 0
        # Bước 4: duyệt từng dòng giỏ, đọc giá và tồn kho THẬT từ database (không tin client).
        for key, quantity in cart.items():
            if not str(key).isdigit() or not validators.validate_quantity(quantity):
                raise ValidationError("Giỏ hàng chứa dữ liệu không hợp lệ.", {"cart": "Dữ liệu giỏ hàng sai."})
            book = book_repository.get_by_id(db, int(key))
            if book is None:
                raise NotFoundError("Có sách trong giỏ không còn tồn tại.")
            if not validators.validate_quantity(quantity, max_stock=book.stock):
                raise InsufficientStockError(
                    f"Sách \"{book.title}\" chỉ còn {book.stock} cuốn, không đủ để đặt {quantity}."
                )
            lines.append((book, quantity))
            total += book.price * quantity

        # Bước 5: ghi đơn hàng và từng dòng chi tiết (lưu lại tên + đơn giá tại thời điểm mua).
        order_id = order_repository.create_order(
            db, user_id, info["receiver_name"], info["phone"], info["address"], total
        )
        for book, quantity in lines:
            order_repository.add_item(db, order_id, book.id, book.title, book.price, quantity)
            # Bước 6: trừ kho có điều kiện; trả False nghĩa là ai đó vừa mua mất hàng.
            if not book_repository.decrease_stock(db, book.id, quantity):
                raise InsufficientStockError(f"Sách \"{book.title}\" vừa hết hàng.")
        db.commit()
        return order_id
    except BaseException:
        # Mọi lỗi (nghiệp vụ lẫn hệ thống) đều hoàn tác toàn bộ thay đổi rồi ném lại cho tầng trên.
        db.rollback()
        raise


def get_user_orders(db, user_id, page=1, per_page=10):
    """Danh sách đơn của một người dùng (mới nhất trước) kèm phân trang."""
    total = order_repository.count_by_user(db, user_id)
    pagination = paginate(total, page, per_page)
    orders = order_repository.list_by_user(
        db, user_id, limit=pagination["per_page"], offset=pagination["offset"]
    )
    return {"orders": orders, "pagination": pagination}


def get_order_detail_for_user(db, order_id, user):
    """Chi tiết đơn hàng, chỉ chủ đơn mới được xem.

    Ném NotFoundError nếu đơn không tồn tại, PermissionDeniedError nếu đơn của người khác.
    """
    order = order_repository.get_by_id(db, order_id)
    if order is None:
        raise NotFoundError("Không tìm thấy đơn hàng.")
    if order.user_id != user.id:
        raise PermissionDeniedError("Bạn không có quyền xem đơn hàng này.")
    order.items = order_repository.get_items(db, order.id)
    return order
