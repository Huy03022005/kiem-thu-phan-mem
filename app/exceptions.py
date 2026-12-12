"""Các ngoại lệ nghiệp vụ của BOOKSHOP.

Service ném các ngoại lệ này khi vi phạm quy tắc nghiệp vụ; route (hoặc error
handler toàn cục) sẽ chuyển chúng thành thông báo/trang lỗi phù hợp.
Mỗi lớp có ``status_code`` tương ứng với mã HTTP sẽ trả về.
"""


class AppError(Exception):
    """Lớp cơ sở cho mọi lỗi nghiệp vụ."""

    status_code = 400

    def __init__(self, message, errors=None):
        super().__init__(message)
        self.message = message
        # errors: dict {tên_trường: thông_báo} để hiển thị lỗi cạnh từng ô nhập.
        self.errors = errors or {}


class ValidationError(AppError):
    """Dữ liệu đầu vào không hợp lệ (HTTP 400)."""

    status_code = 400


class AuthenticationError(AppError):
    """Sai thông tin đăng nhập hoặc tài khoản bị khóa (HTTP 401)."""

    status_code = 401


class PermissionDeniedError(AppError):
    """Không đủ quyền thực hiện thao tác (HTTP 403)."""

    status_code = 403


class NotFoundError(AppError):
    """Không tìm thấy đối tượng (HTTP 404)."""

    status_code = 404


class ConflictError(AppError):
    """Xung đột dữ liệu: trùng tên, danh mục đang được sử dụng... (HTTP 409)."""

    status_code = 409


class InsufficientStockError(AppError):
    """Không đủ tồn kho để đáp ứng yêu cầu (HTTP 409)."""

    status_code = 409
