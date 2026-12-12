"""Service giỏ hàng (UC-07).

Giỏ hàng là một dict {"<book_id>": số_lượng} được lưu trong session (hỗ trợ cả Guest lẫn User).
Các hàm nhận dict ``cart`` và TRẢ VỀ dict mới, không phụ thuộc Flask nên rất dễ kiểm thử.
Giá luôn được đọc lại từ database, không bao giờ tin giá do trình duyệt gửi.
"""
from app.exceptions import InsufficientStockError, NotFoundError, ValidationError
from app.repositories import book_repository
from app.utils import validators


def _key(book_id):
    """Khóa của sách trong giỏ luôn là chuỗi (vì session lưu JSON, khóa số sẽ bị đổi thành chuỗi)."""
    return str(book_id)


def add_to_cart(db, cart, book_id, quantity=1):
    """Thêm ``quantity`` cuốn sách vào giỏ (cộng dồn nếu đã có). Trả về giỏ mới."""
    # Bước 1: số lượng phải là số nguyên >= 1.
    if not validators.validate_quantity(quantity):
        raise ValidationError("Số lượng phải là số nguyên lớn hơn hoặc bằng 1.")
    # Bước 2: sách phải tồn tại.
    book = book_repository.get_by_id(db, book_id)
    if book is None:
        raise NotFoundError("Sách không tồn tại.")
    # Bước 3: hết hàng thì không thêm.
    if book.stock <= 0:
        raise InsufficientStockError(f"Sách \"{book.title}\" đã hết hàng.")
    # Bước 4: tổng số lượng sau khi cộng dồn không được vượt tồn kho.
    new_cart = dict(cart)
    new_quantity = new_cart.get(_key(book.id), 0) + quantity
    if not validators.validate_quantity(new_quantity, max_stock=book.stock):
        raise InsufficientStockError(f"Chỉ còn {book.stock} cuốn \"{book.title}\" trong kho.")
    new_cart[_key(book.id)] = new_quantity
    return new_cart


def update_cart_item(db, cart, book_id, quantity):
    """Đặt số lượng của một dòng trong giỏ. Trả về giỏ mới."""
    if not validators.validate_quantity(quantity):
        raise ValidationError("Số lượng phải là số nguyên lớn hơn hoặc bằng 1.")
    if _key(book_id) not in cart:
        raise NotFoundError("Sách này chưa có trong giỏ hàng.")
    book = book_repository.get_by_id(db, book_id)
    if book is None:
        raise NotFoundError("Sách không còn tồn tại.")
    if not validators.validate_quantity(quantity, max_stock=book.stock):
        raise InsufficientStockError(f"Chỉ còn {book.stock} cuốn \"{book.title}\" trong kho.")
    new_cart = dict(cart)
    new_cart[_key(book_id)] = quantity
    return new_cart


def remove_from_cart(cart, book_id):
    """Xóa một dòng khỏi giỏ. Ném NotFoundError nếu dòng đó không có trong giỏ."""
    if _key(book_id) not in cart:
        raise NotFoundError("Sách này chưa có trong giỏ hàng.")
    new_cart = dict(cart)
    del new_cart[_key(book_id)]
    return new_cart


def calculate_total(items):
    """Tổng tiền = tổng (đơn giá x số lượng) của các dòng. Giỏ rỗng cho kết quả 0."""
    total = 0
    for item in items:
        total += item["book"].price * item["quantity"]
    return total


def count_items(cart):
    """Tổng số cuốn trong giỏ (để hiện trên thanh điều hướng)."""
    return sum(q for q in cart.values() if isinstance(q, int))


def get_cart_details(db, cart):
    """Dựng danh sách dòng giỏ hàng kèm thông tin sách thật từ database.

    Sách đã bị xóa khỏi hệ thống sẽ bị bỏ qua (không tính vào tổng tiền).
    """
    items = []
    for key, quantity in cart.items():
        # Giỏ nằm trong cookie nên có thể bị chỉnh sửa: bỏ qua mọi khóa/giá trị không hợp lệ.
        if not str(key).isdigit() or not validators.validate_quantity(quantity):
            continue
        book = book_repository.get_by_id(db, int(key))
        if book is None:
            continue
        items.append({"book": book, "quantity": quantity, "subtotal": book.price * quantity})
    total = calculate_total(items)
    return {
        "items": items,
        "total_amount": total,
        "total_quantity": sum(i["quantity"] for i in items),
        "is_empty": len(items) == 0,
    }
