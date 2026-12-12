# BOOKSHOP – Website bán sách (Flask + SQLite)

## 1. Giới thiệu dự án

BOOKSHOP là website bán sách trực tuyến gồm 14 Use Case (đăng ký/đăng nhập, duyệt và tìm sách, giỏ hàng, đặt hàng, lịch sử đơn, và khu quản trị: danh mục, sách, khách hàng, đơn hàng, thống kê doanh thu, xuất Excel).

Dự án phục vụ môn **Kiểm thử phần mềm**: mã nguồn được chia lớp (route → service → repository → SQLite) để từng hàm nghiệp vụ có thể kiểm thử hộp trắng độc lập. Xem `WHITE_BOX_TESTING.md` và `TESTING_GUIDE.md`.

## 2. Công nghệ sử dụng

| Thành phần | Công nghệ |
|---|---|
| Backend | Python 3.11+, Flask (Application Factory + Blueprint) |
| Cơ sở dữ liệu | SQLite (module `sqlite3`, câu lệnh tham số hóa, không dùng ORM) |
| Bảo mật | Werkzeug (băm mật khẩu), Flask-WTF (CSRF), session có token thu hồi được |
| Giao diện | HTML5, CSS3, JavaScript, Bootstrap 5 (đã kèm sẵn trong `app/static/vendor`, không cần Internet), Jinja2 |
| Xuất báo cáo | openpyxl (.xlsx) |
| Kiểm thử | pytest, pytest-cov, `unittest.mock`/`monkeypatch`, Flask Test Client |

## 3. Cấu trúc thư mục

```text
BOOKSHOP/
├── app/
│   ├── models/
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── book.py
│   │   ├── category.py
│   │   ├── order.py
│   │   ├── order_item.py
│   │   └── user.py
│   ├── repositories/
│   │   ├── __init__.py
│   │   ├── book_repository.py
│   │   ├── category_repository.py
│   │   ├── order_repository.py
│   │   └── user_repository.py
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── admin_routes.py
│   │   ├── api_routes.py
│   │   ├── auth_routes.py
│   │   ├── book_routes.py
│   │   ├── cart_routes.py
│   │   └── order_routes.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── admin_service.py
│   │   ├── auth_service.py
│   │   ├── book_service.py
│   │   ├── cart_service.py
│   │   ├── order_service.py
│   │   └── statistics_service.py
│   ├── static/
│   │   ├── css/
│   │   │   └── style.css
│   │   ├── images/
│   │   │   └── .gitkeep
│   │   ├── js/
│   │   │   └── main.js
│   │   ├── uploads/
│   │   │   └── .gitkeep
│   │   └── vendor/
│   │       └── bootstrap/
│   │           ├── bootstrap.bundle.min.js
│   │           └── bootstrap.min.css
│   ├── templates/
│   │   ├── admin/
│   │   │   ├── base_admin.html
│   │   │   ├── book_form.html
│   │   │   ├── books.html
│   │   │   ├── categories.html
│   │   │   ├── customers.html
│   │   │   ├── dashboard.html
│   │   │   ├── order_detail.html
│   │   │   └── orders.html
│   │   ├── auth/
│   │   │   ├── login.html
│   │   │   └── register.html
│   │   ├── books/
│   │   │   ├── detail.html
│   │   │   └── list.html
│   │   ├── cart/
│   │   │   └── cart.html
│   │   ├── errors/
│   │   │   └── error.html
│   │   ├── orders/
│   │   │   ├── checkout.html
│   │   │   ├── detail.html
│   │   │   └── history.html
│   │   ├── _macros.html
│   │   ├── base.html
│   │   └── home.html
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── decorators.py
│   │   ├── helpers.py
│   │   └── validators.py
│   ├── __init__.py
│   ├── config.py
│   ├── db.py
│   ├── exceptions.py
│   ├── schema.sql
│   └── seed.py
├── instance/
│   └── .gitkeep
├── scripts/
│   ├── mutation_check.py
│   └── seed_database.py
├── tests/
│   ├── conftest.py
│   ├── test_admin_book.py
│   ├── test_admin_category.py
│   ├── test_admin_customer.py
│   ├── test_admin_order.py
│   ├── test_admin_statistics.py
│   ├── test_api.py
│   ├── test_auth_login.py
│   ├── test_auth_logout.py
│   ├── test_auth_register.py
│   ├── test_book_catalog.py
│   ├── test_book_detail.py
│   ├── test_book_search.py
│   ├── test_cart.py
│   ├── test_error_branches.py
│   ├── test_helpers.py
│   ├── test_order_checkout.py
│   ├── test_order_history.py
│   └── test_seed.py
├── .coveragerc
├── .gitignore
├── config.py
├── COVERAGE_REPORT.txt
├── pytest.ini
├── README.md
├── requirements.txt
├── run.py
├── TESTING_GUIDE.md
└── WHITE_BOX_TESTING.md
```

## 4. Cài đặt Python

Cần **Python 3.11 trở lên** (dự án đã được chạy thử với Python 3.12). Kiểm tra trong PowerShell:

```powershell
python --version
```

Nếu chưa có, tải tại <https://www.python.org/downloads/> và tick **"Add python.exe to PATH"** khi cài.

## 5. Tạo virtual environment

Mở PowerShell tại thư mục dự án (thư mục chứa `run.py`):

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

Nếu PowerShell báo lỗi "running scripts is disabled", chạy lệnh sau rồi kích hoạt lại (chỉ có hiệu lực trong cửa sổ hiện tại):

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

## 6. Cài requirements

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 7. Khởi tạo database

Database nằm ở `instance\bookshop.db` (tự tạo thư mục nếu chưa có). Script dưới đây tạo toàn bộ bảng **và** nạp dữ liệu mẫu (bước 8):

```powershell
python scripts/seed_database.py
```

Nếu chỉ muốn bảng rỗng, bỏ qua script và chạy thẳng `python run.py` – lần chạy đầu sẽ tự tạo các bảng.

## 8. Tạo dữ liệu mẫu

```powershell
python scripts/seed_database.py          # nạp nếu database còn trống
python scripts/seed_database.py --reset  # xóa sạch rồi nạp lại từ đầu
```

Dữ liệu mẫu: 1 ADMIN, 5 USER, 8 danh mục, 33 quyển sách (1 quyển hết hàng để thử nghiệm), 12 đơn hàng đủ 4 trạng thái.

## 9. Chạy ứng dụng

```powershell
python run.py
```

Mở trình duyệt tại <http://127.0.0.1:5000>. Dừng bằng `Ctrl + C`.

Đặt khóa bí mật riêng khi triển khai thật (không dùng giá trị mặc định):

```powershell
$env:SECRET_KEY = "mot-chuoi-ngau-nhien-dai"
```

## 10. Tài khoản đăng nhập mẫu

| Vai trò | Tên đăng nhập | Mật khẩu |
|---|---|---|
| ADMIN | `admin` | `Admin@123` |
| USER | `user1`, `user2`, `user3`, `user4`, `user5` | `User@1234` |

> Đây chỉ là tài khoản **mẫu cho môn học**. Mật khẩu được lưu dạng băm (scrypt), không lưu văn bản thường. Đổi hết trước khi dùng cho mục đích thật.

## 11. Chức năng của USER (và khách vãng lai)

| Use Case | Đường dẫn | Ghi chú |
|---|---|---|
| UC-01 Đăng ký | `GET/POST /auth/register` | Vai trò luôn là USER |
| UC-02 Đăng nhập | `GET/POST /auth/login` | ADMIN được chuyển tới dashboard |
| UC-03 Đăng xuất | `GET/POST /auth/logout` | Hủy phiên trong database |
| UC-04 Trang chủ, danh mục | `GET /`, `GET /category/<id>` | Phân trang 8 sách/trang |
| UC-05 Tìm kiếm | `GET /search?keyword=...` | Theo tiêu đề/tác giả, có dấu, không phân biệt hoa thường |
| UC-06 Chi tiết sách | `GET /book/<id>` | Kèm sách cùng thể loại |
| UC-07 Giỏ hàng | `GET /cart`, `POST /cart/add`, `/cart/update`, `/cart/remove` | Guest cũng dùng được (lưu trong session) |
| UC-08 Đặt hàng | `GET/POST /order/checkout` | Cần đăng nhập; giỏ của khách được giữ lại sau khi đăng nhập |
| UC-09 Lịch sử đơn | `GET /order/history`, `GET /order/<id>` | Chỉ xem đơn của chính mình (403 nếu xem đơn người khác) |

## 12. Chức năng của ADMIN

| Use Case | Đường dẫn |
|---|---|
| UC-10 Danh mục | `GET /admin/categories`, `POST /admin/categories/create`, `/update/<id>`, `/delete/<id>` |
| UC-11 Sách | `GET /admin/books`, `GET/POST /admin/books/create`, `GET/POST /admin/books/edit/<id>`, `POST /admin/books/delete/<id>` |
| UC-12 Khách hàng | `GET /admin/customers?q=...` |
| UC-13 Đơn hàng | `GET /admin/orders`, `GET /admin/orders/<id>`, `POST /admin/orders/update-status`, `POST /admin/orders/delete/<id>` |
| UC-14 Thống kê | `GET /admin/dashboard`, `GET /admin/export-excel` |

Ngoài ra có API JSON chỉ đọc: `GET /api/books`, `GET /api/books/<id>`.

### Các quy tắc nghiệp vụ do dự án tự đặt thêm (đặc tả không nói rõ)

Những điểm sau là **lựa chọn thiết kế**, hãy đối chiếu với đặc tả gốc của giảng viên và sửa nếu khác:

- **Chuyển trạng thái đơn:** `PENDING → SHIPPING/CANCELLED`, `SHIPPING → COMPLETED/CANCELLED`; `COMPLETED` và `CANCELLED` là trạng thái cuối. Bảng này nằm ở `ALLOWED_TRANSITIONS` trong `app/models/order.py`.
- **Hoàn kho:** hủy đơn, hoặc xóa đơn đang `PENDING`/`SHIPPING`, sẽ cộng lại tồn kho.
- **Một phiên đăng nhập cho mỗi tài khoản:** đăng nhập ở nơi khác sẽ làm phiên cũ hết hiệu lực (do token phiên lưu trong database).
- **Giá tiền** lưu là số nguyên đồng (VND).
- **Họ tên** là trường tùy chọn khi đăng ký (phục vụ tìm kiếm khách hàng theo tên).
- **Ảnh bìa:** nếu sách chưa có ảnh, giao diện vẽ bìa mặc định từ tên sách. Ảnh tải lên lưu tại `app/static/uploads/` (tối đa 2 MB; png/jpg/jpeg/gif/webp).
- **Xóa sách đã từng được đặt:** cho phép; chi tiết đơn vẫn giữ tên và giá tại thời điểm mua.

## 13. Cách chạy kiểm thử

```powershell
pytest                       # chạy toàn bộ test
pytest tests/test_cart.py -v # chạy riêng một Use Case
```

Mỗi test dùng một file SQLite tạm riêng nên **không ảnh hưởng** tới `instance\bookshop.db`. Chi tiết xem `TESTING_GUIDE.md`.

## 14. Cách xem báo cáo coverage

```powershell
pytest --cov=app --cov-branch --cov-report=term-missing
pytest --cov=app --cov-branch --cov-report=html
Start-Process htmlcov\index.html
```

Bản chụp kết quả coverage đã chạy khi bàn giao nằm ở `COVERAGE_REPORT.txt`.

## Gỡ rối thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| `Address already in use` | Cổng 5000 đang bận: đóng chương trình đang dùng cổng đó hoặc đổi `port=` trong `run.py` |
| Chữ tiếng Việt lỗi trong console | `chcp 65001` trước khi chạy script |
| `module 'hashlib' has no attribute 'scrypt'` | Bản Python thiếu scrypt: đổi `PASSWORD_HASH_METHOD` trong `app/services/auth_service.py` thành `"pbkdf2:sha256"` rồi nạp lại dữ liệu mẫu bằng `--reset` |
| `no such table` | Chưa tạo database: chạy `python scripts/seed_database.py` |
| Đăng nhập báo "Sai tên đăng nhập hoặc mật khẩu" với tài khoản mẫu | Database chưa có dữ liệu mẫu hoặc đã bị sửa: `python scripts/seed_database.py --reset` |
