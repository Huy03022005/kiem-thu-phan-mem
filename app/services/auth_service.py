"""Service xác thực: đăng ký (UC-01), đăng nhập (UC-02), phiên đăng nhập (UC-03).

Toàn bộ quy tắc nghiệp vụ nằm ở đây; route chỉ nhận request và gọi các hàm này.
Các hàm nhận ``db`` làm tham số để dễ kiểm thử và có thể mock repository.
"""
import hmac
import secrets
import sqlite3

from werkzeug.security import check_password_hash, generate_password_hash

from app.exceptions import AuthenticationError, ConflictError, ValidationError
from app.repositories import user_repository
from app.utils import validators
from app.utils.helpers import normalize_text

# Thuật toán băm mật khẩu. Test có thể đổi sang giá trị nhẹ hơn để chạy nhanh.
PASSWORD_HASH_METHOD = "scrypt"


def hash_password(password):
    """Băm mật khẩu. Không bao giờ lưu mật khẩu dạng văn bản vào database."""
    return generate_password_hash(password, method=PASSWORD_HASH_METHOD)


def verify_password(password_hash, password):
    """True nếu mật khẩu nhập vào khớp với giá trị băm đã lưu."""
    return check_password_hash(password_hash, password)


def validate_registration_data(username, email, password, confirm_password, full_name=""):
    """Kiểm tra định dạng dữ liệu đăng ký; trả về dict lỗi {trường: thông báo} (rỗng nếu hợp lệ)."""
    errors = {}
    if not validators.validate_username(username):
        errors["username"] = "Tên đăng nhập gồm 3-30 ký tự: chữ không dấu, số, dấu _ hoặc dấu chấm."
    if not validators.validate_email(email):
        errors["email"] = "Email không hợp lệ."
    if not validators.validate_password(password):
        errors["password"] = "Mật khẩu cần 8-128 ký tự, gồm ít nhất một chữ cái và một chữ số."
    # Chỉ so sánh xác nhận khi mật khẩu đã hợp lệ để tránh báo hai lỗi cho cùng một ô.
    elif password != confirm_password:
        errors["confirm_password"] = "Mật khẩu xác nhận không khớp."
    if full_name and len(full_name) > 100:
        errors["full_name"] = "Họ tên tối đa 100 ký tự."
    return errors


def register_user(db, username, email, password, confirm_password, full_name="", requested_role=None):
    """Đăng ký tài khoản mới và trả về đối tượng User.

    Ném ValidationError nếu dữ liệu sai hoặc cố đăng ký quyền khác USER,
    ConflictError nếu username/email đã tồn tại.
    """
    # Bước 1: không bao giờ cho người dùng tự chọn vai trò. Nếu client gửi role khác USER (ví dụ
    # sửa form để gửi role=ADMIN) thì từ chối thẳng, tránh tấn công leo thang đặc quyền.
    if requested_role and normalize_text(requested_role).upper() != "USER":
        raise ValidationError("Không thể tự đăng ký vai trò này.", {"role": "Vai trò không hợp lệ."})

    # Bước 2: chuẩn hóa đầu vào (mật khẩu KHÔNG được strip vì khoảng trắng có thể là một phần mật khẩu).
    username = normalize_text(username)
    email = normalize_text(email)
    full_name = normalize_text(full_name)

    # Bước 3: kiểm tra định dạng. Có lỗi thì dừng ngay, chưa chạm vào database.
    errors = validate_registration_data(username, email, password, confirm_password, full_name)
    if errors:
        raise ValidationError("Dữ liệu đăng ký không hợp lệ.", errors)

    # Bước 4: kiểm tra trùng. Gom cả hai lỗi để người dùng sửa một lần.
    duplicates = {}
    if user_repository.get_by_username(db, username) is not None:
        duplicates["username"] = "Tên đăng nhập đã tồn tại."
    if user_repository.get_by_email(db, email) is not None:
        duplicates["email"] = "Email đã được sử dụng."
    if duplicates:
        raise ConflictError("Tài khoản đã tồn tại.", duplicates)

    # Bước 5: lưu với mật khẩu đã băm và role cố định USER.
    try:
        user_id = user_repository.create(
            db, username, email, hash_password(password), role="USER", full_name=full_name
        )
        db.commit()
    except sqlite3.IntegrityError:
        # Hai request đăng ký cùng lúc có thể cùng vượt qua bước 4; ràng buộc UNIQUE là chốt chặn cuối.
        db.rollback()
        raise ConflictError("Tài khoản đã tồn tại.", {"username": "Tên đăng nhập hoặc email đã tồn tại."})
    return user_repository.get_by_id(db, user_id)


def authenticate(db, username, password):
    """Kiểm tra thông tin đăng nhập; trả về User nếu đúng.

    Ném ValidationError nếu để trống, AuthenticationError nếu sai thông tin hoặc tài khoản bị khóa.
    """
    username = normalize_text(username)
    # Bước 1: không để trống tên đăng nhập hoặc mật khẩu.
    if not username or not password:
        raise ValidationError("Vui lòng nhập tên đăng nhập và mật khẩu.")

    # Bước 2: dùng CÙNG một thông báo cho "không có tài khoản" và "sai mật khẩu"
    # để kẻ tấn công không dò được tên đăng nhập nào tồn tại.
    user = user_repository.get_by_username(db, username)
    if user is None or not verify_password(user.password_hash, password):
        raise AuthenticationError("Sai tên đăng nhập hoặc mật khẩu.")

    # Bước 3: chỉ báo "bị vô hiệu hóa" sau khi mật khẩu đã đúng.
    if not user.is_active:
        raise AuthenticationError("Tài khoản đã bị vô hiệu hóa.")
    return user


def issue_session_token(db, user_id):
    """Tạo mã phiên ngẫu nhiên, lưu vào database và trả về để route đặt vào session cookie."""
    token = secrets.token_hex(16)
    user_repository.update_session_token(db, user_id, token)
    db.commit()
    return token


def revoke_session(db, user_id):
    """Hủy mã phiên trong database: mọi cookie cũ mang mã này lập tức vô hiệu (UC-03)."""
    user_repository.update_session_token(db, user_id, None)
    db.commit()


def get_user_from_session(db, user_id, token):
    """Trả về User nếu (user_id, token) trong session còn hiệu lực, ngược lại trả về None."""
    # Thiếu thông tin phiên => chưa đăng nhập.
    if not user_id or not token or not isinstance(token, str):
        return None
    user = user_repository.get_by_id(db, user_id)
    # Tài khoản bị xóa/khóa hoặc đã đăng xuất (token trong DB là NULL) => phiên không còn hiệu lực.
    if user is None or not user.is_active or not user.session_token:
        return None
    # So sánh hằng thời gian để tránh rò rỉ thông tin qua thời gian phản hồi.
    if not hmac.compare_digest(user.session_token, token):
        return None
    return user
