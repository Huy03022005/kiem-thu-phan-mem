"""Các hàm kiểm tra dữ liệu đầu vào.

Quy ước: mỗi hàm trả về True nếu dữ liệu hợp lệ, False nếu không hợp lệ và KHÔNG ném lỗi.
Service dựa vào kết quả này để tạo thông báo lỗi cho người dùng.
"""
import math
import re

from app.models.order import ORDER_STATUSES

USERNAME_PATTERN = re.compile(r"[A-Za-z0-9_.]{3,30}")
EMAIL_PATTERN = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
PHONE_PATTERN = re.compile(r"(0|\+84)\d{9}")


def validate_text(value, min_length=1, max_length=255):
    """Chuỗi sau khi cắt khoảng trắng phải có độ dài trong [min_length, max_length]."""
    # Bước 1: bắt buộc là chuỗi (None, số, list... đều không hợp lệ).
    if not isinstance(value, str):
        return False
    # Bước 2: kiểm tra độ dài sau khi bỏ khoảng trắng đầu/cuối.
    return min_length <= len(value.strip()) <= max_length


def validate_username(username):
    """Tên đăng nhập 3-30 ký tự: chữ cái không dấu, số, dấu gạch dưới, dấu chấm."""
    if not isinstance(username, str):
        return False
    return USERNAME_PATTERN.fullmatch(username) is not None


def validate_email(email):
    """Email đúng định dạng cơ bản và không dài quá 120 ký tự."""
    if not isinstance(email, str):
        return False
    if len(email) > 120:
        return False
    return EMAIL_PATTERN.fullmatch(email) is not None


def validate_password(password):
    """Mật khẩu 8-128 ký tự, có ít nhất một chữ cái và một chữ số."""
    if not isinstance(password, str):
        return False
    if len(password) < 8 or len(password) > 128:
        return False
    has_letter = any(ch.isalpha() for ch in password)
    has_digit = any(ch.isdigit() for ch in password)
    return has_letter and has_digit


def validate_phone(phone):
    """Số điện thoại Việt Nam: 0xxxxxxxxx hoặc +84xxxxxxxxx (cho phép khoảng trắng ngăn cách)."""
    if not isinstance(phone, str):
        return False
    compact = phone.replace(" ", "")
    return PHONE_PATTERN.fullmatch(compact) is not None


def validate_receiver_name(name):
    return validate_text(name, 2, 100)


def validate_address(address):
    return validate_text(address, 5, 255)


def validate_category_name(name):
    return validate_text(name, 1, 100)


def validate_book_title(title):
    return validate_text(title, 1, 200)


def validate_author(author):
    return validate_text(author, 1, 100)


def validate_book_price(price):
    """Giá sách hợp lệ khi là số hữu hạn và không âm (giá 0 được chấp nhận)."""
    # Bước 1: Kiểm tra giá có bị bỏ trống hay không.
    if price is None:
        return False
    # Bước 2: Kiểm tra giá có phải kiểu số hợp lệ hay không (bool là con của int nên loại riêng).
    if isinstance(price, bool) or not isinstance(price, (int, float)):
        return False
    # Bước 3: NaN và vô cực không phải giá hợp lệ.
    if isinstance(price, float) and (math.isnan(price) or math.isinf(price)):
        return False
    # Bước 4: Không chấp nhận giá nhỏ hơn 0.
    if price < 0:
        return False
    # Nếu vượt qua tất cả điều kiện thì dữ liệu hợp lệ.
    return True


def validate_stock(stock):
    """Tồn kho phải là số nguyên không âm."""
    if isinstance(stock, bool) or not isinstance(stock, int):
        return False
    return stock >= 0


def validate_quantity(quantity, max_stock=None):
    """Số lượng mua phải là số nguyên >= 1 và (nếu có) không vượt quá tồn kho ``max_stock``."""
    if isinstance(quantity, bool) or not isinstance(quantity, int):
        return False
    if quantity < 1:
        return False
    if max_stock is not None and quantity > max_stock:
        return False
    return True


def validate_order_status(status):
    """Trạng thái đơn hàng phải nằm trong danh sách cho phép."""
    return status in ORDER_STATUSES
