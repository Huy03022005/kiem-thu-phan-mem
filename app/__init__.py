"""Application Factory của BOOKSHOP.

``create_app`` tạo một ứng dụng Flask mới mỗi lần gọi, nhờ vậy mỗi test có thể có
cấu hình và database riêng, không dùng chung biến toàn cục.
"""
import os

from flask import Flask, g, jsonify, render_template, request, session
from flask_wtf.csrf import CSRFError, CSRFProtect

from app import db as database
from app.config import DevelopmentConfig
from app.exceptions import AppError
from app.models.order import STATUS_BADGES, STATUS_LABELS
from app.repositories import category_repository
from app.services import auth_service, cart_service
from app.utils.helpers import format_vnd

csrf = CSRFProtect()

ERROR_TITLES = {
    400: "Yêu cầu không hợp lệ",
    401: "Chưa xác thực",
    403: "Không có quyền truy cập",
    404: "Không tìm thấy trang",
    409: "Xung đột dữ liệu",
    413: "Tệp tải lên quá lớn",
    500: "Lỗi hệ thống",
}


def create_app(config_object=None, overrides=None):
    """Tạo ứng dụng Flask.

    ``config_object``: lớp cấu hình (mặc định DevelopmentConfig).
    ``overrides``: dict ghi đè một số khóa (ví dụ đường dẫn database của test).
    """
    app = Flask(__name__)
    app.config.from_object(config_object or DevelopmentConfig)
    if overrides:
        app.config.update(overrides)

    csrf.init_app(app)
    database.init_app(app)
    _register_blueprints(app)
    _register_hooks(app)
    _register_error_handlers(app)
    app.jinja_env.filters["vnd"] = format_vnd
    app.jinja_env.filters["status_label"] = lambda s: STATUS_LABELS.get(s, s)
    app.jinja_env.filters["status_badge"] = lambda s: STATUS_BADGES.get(s, "secondary")
    return app


def _register_blueprints(app):
    from app.routes.admin_routes import admin_bp
    from app.routes.api_routes import api_bp
    from app.routes.auth_routes import auth_bp
    from app.routes.book_routes import books_bp
    from app.routes.cart_routes import cart_bp
    from app.routes.order_routes import orders_bp

    for blueprint in (books_bp, auth_bp, cart_bp, orders_bp, admin_bp, api_bp):
        app.register_blueprint(blueprint)


def _register_hooks(app):
    @app.before_request
    def load_current_user():
        """Mỗi request: đọc session và xác định người dùng hiện tại (hoặc None nếu là Guest)."""
        g.current_user = None
        user_id = session.get("user_id")
        token = session.get("token")
        if user_id and token:
            g.current_user = auth_service.get_user_from_session(database.get_db(), user_id, token)
            if g.current_user is None:
                # Cookie cũ (đã đăng xuất hoặc tài khoản bị khóa) => xóa thông tin đăng nhập cũ.
                session.pop("user_id", None)
                session.pop("token", None)

    @app.context_processor
    def inject_globals():
        """Biến dùng chung cho mọi template: người dùng, danh mục điều hướng, số cuốn trong giỏ."""
        try:
            categories = category_repository.get_all(database.get_db())
        except Exception:  # noqa: BLE001 - trang lỗi vẫn phải hiển thị được khi DB hỏng
            categories = []
        cart = session.get("cart", {})
        return {
            "current_user": getattr(g, "current_user", None),
            "nav_categories": categories,
            "cart_count": cart_service.count_items(cart) if isinstance(cart, dict) else 0,
        }


def _render_error(status, message=None):
    """Trả về JSON cho đường dẫn /api/, trang HTML cho phần còn lại."""
    title = ERROR_TITLES.get(status, "Có lỗi xảy ra")
    if request.path.startswith("/api/"):
        return jsonify({"error": message or title, "status": status}), status
    return render_template("errors/error.html", status=status, title=title, message=message), status


def _register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(error):
        # Lỗi nghiệp vụ không được route nào bắt (404 danh mục, 403 đơn của người khác...).
        return _render_error(error.status_code, error.message)

    @app.errorhandler(CSRFError)
    def handle_csrf_error(error):
        return _render_error(400, "Phiên làm việc đã hết hạn hoặc yêu cầu không hợp lệ (CSRF). Hãy tải lại trang.")

    @app.errorhandler(400)
    def bad_request(error):
        return _render_error(400, "Yêu cầu không hợp lệ.")

    @app.errorhandler(403)
    def forbidden(error):
        return _render_error(403, "Bạn không có quyền truy cập chức năng này.")

    @app.errorhandler(404)
    def not_found(error):
        return _render_error(404, "Trang bạn tìm không tồn tại.")

    @app.errorhandler(405)
    def method_not_allowed(error):
        return _render_error(405, "Phương thức không được hỗ trợ.")

    @app.errorhandler(413)
    def too_large(error):
        return _render_error(413, "Tệp tải lên vượt quá 2 MB.")

    @app.errorhandler(500)
    def server_error(error):
        return _render_error(500, "Máy chủ gặp sự cố. Vui lòng thử lại sau.")
