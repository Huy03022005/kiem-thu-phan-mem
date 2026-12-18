# Hướng dẫn kiểm thử BOOKSHOP

Tài liệu này hướng dẫn cài đặt, chạy ứng dụng, chạy test và đọc báo cáo coverage. Mọi lệnh dùng được trong **Windows PowerShell** (chạy ở thư mục chứa `run.py`).

## 1. Cài đặt môi trường

```powershell
python --version                      # cần 3.11 trở lên
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Nếu PowerShell chặn script: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`.

## 2. Khởi tạo database và dữ liệu mẫu

```powershell
python scripts/seed_database.py            # tạo bảng + nạp dữ liệu nếu database còn trống
python scripts/seed_database.py --reset    # xóa dữ liệu cũ rồi nạp lại
python scripts/seed_database.py --db instance\thu_nghiem.db   # dùng file database khác
```

## 3. Chạy ứng dụng

```powershell
python run.py
```

Truy cập <http://127.0.0.1:5000>. Đăng nhập thử bằng `admin / Admin@123` hoặc `user1 / User@1234`.

## 3.1. Kiểm thử hộp đen bằng Selenium

Cài thêm Selenium trong bước cài requirements và bảo đảm máy có Google Chrome/Chromium. Mỗi Use Case có một file riêng trong `blackbox_tests/`. Có thể chạy toàn bộ hoặc chỉ chạy một Use Case; runner tự khởi tạo database mẫu tạm, bật CSRF và xuất trạng thái vào Excel:

```powershell
python scripts/blackbox_selenium.py                 # chạy toàn bộ 14 UC
python scripts/blackbox_selenium.py UC-01           # chỉ chạy UC-01
python scripts/blackbox_selenium.py UC-01 --headed # hiện cửa sổ Chrome và tự chạy UC-01
python scripts/blackbox_selenium.py --headed       # hiện cửa sổ Chrome khi chạy toàn bộ
python -m blackbox_tests.uc_01_register             # chạy file UC-01 trực tiếp
```

Mặc định báo cáo được tạo tại `bao_cao_kiem_thu_hop_den.xlsx`. Có thể chỉ định đường dẫn khác bằng `--output`:

```powershell
python scripts/blackbox_selenium.py UC-01 --output reports\kiem_thu.xlsx
```

Runner dùng Selenium Manager để tìm/tải driver tương thích khi cần; lần chạy đầu có thể cần kết nối Internet.
Nếu đã cài ChromeDriver tương thích ở vị trí riêng, đặt biến môi trường `CHROMEDRIVER` trỏ tới file thực thi đó trước khi chạy.

## 4. Chạy toàn bộ test

```powershell
pytest
```

Kết quả mong đợi khi bàn giao: **502 test, tất cả đều qua**. Thêm `-v` để xem tên từng test, `-x` để dừng ở lỗi đầu tiên, `-k "tu_khoa"` để lọc theo tên.

Cách tổ chức test:

- Mỗi test có **file SQLite tạm riêng** (fixture `db_path` dùng `tmp_path` của pytest) nên không chạm vào `instance\bookshop.db` và không phụ thuộc thứ tự chạy.
- Fixture `db` dùng để gọi trực tiếp service và kiểm tra dữ liệu; fixture `client`, `user_client`, `admin_client` dùng cho test qua HTTP.
- Fixture `make_user`, `make_category`, `make_book`, `make_order` tạo dữ liệu nhanh (xem `tests/conftest.py`).
- Test không chỉ kiểm tra mã HTTP mà còn kiểm tra **trạng thái database** sau khi xử lý (ví dụ: lỗi giữa chừng thì không có đơn hàng và kho không bị trừ).

## 5. Chạy test theo từng Use Case

| Use Case | Lệnh |
|---|---|
| UC-01 Đăng ký | `pytest tests/test_auth_register.py -v` |
| UC-02 Đăng nhập | `pytest tests/test_auth_login.py -v` |
| UC-03 Đăng xuất | `pytest tests/test_auth_logout.py -v` |
| UC-04 Duyệt sách | `pytest tests/test_book_catalog.py -v` |
| UC-05 Tìm kiếm | `pytest tests/test_book_search.py -v` |
| UC-06 Chi tiết sách | `pytest tests/test_book_detail.py -v` |
| UC-07 Giỏ hàng | `pytest tests/test_cart.py -v` |
| UC-08 Đặt hàng | `pytest tests/test_order_checkout.py -v` |
| UC-09 Lịch sử đơn | `pytest tests/test_order_history.py -v` |
| UC-10 Danh mục | `pytest tests/test_admin_category.py -v` |
| UC-11 Sách (admin) | `pytest tests/test_admin_book.py -v` |
| UC-12 Khách hàng | `pytest tests/test_admin_customer.py -v` |
| UC-13 Đơn hàng (admin) | `pytest tests/test_admin_order.py -v` |
| UC-14 Thống kê, Excel | `pytest tests/test_admin_statistics.py -v` |
| HTTP, CSRF, lỗi 403/404/500, API | `pytest tests/test_api.py -v` |
| Các nhánh lỗi bổ sung | `pytest tests/test_error_branches.py -v` |
| Hàm tiện ích, dữ liệu mẫu | `pytest tests/test_helpers.py tests/test_seed.py -v` |

Chạy riêng một test: `pytest tests/test_cart.py::test_add_valid_book -v`.

Chạy theo kỹ thuật (tên test/chú thích nêu rõ kỹ thuật): ví dụ test ma trận trạng thái đơn hàng `pytest tests/test_admin_order.py -k transition_matrix -v`.

## 6. Xem báo cáo coverage

```powershell
pytest --cov=app --cov-branch --cov-report=term-missing   # in ngay trong PowerShell
pytest --cov=app --cov-branch --cov-report=html           # tạo thư mục htmlcov\
Start-Process htmlcov\index.html                          # mở báo cáo HTML
```

Trong báo cáo HTML, bấm vào từng file: dòng **xanh** đã chạy, dòng **đỏ** chưa chạy, dòng **vàng** là nhánh `if` mới chỉ chạy một chiều (đúng hoặc sai).

## 7. Giải thích kết quả coverage

Ví dụ một dòng của báo cáo:

```text
Name                         Stmts   Miss Branch BrPart  Cover   Missing
app/services/cart_service.py    56      0     26      0   100%
app/__init__.py                 84      1     10      1    98%   40->43, 115
```

| Cột | Ý nghĩa |
|---|---|
| `Stmts` | Số câu lệnh (statement) trong file |
| `Miss` | Số câu lệnh **chưa** được test chạy tới (Statement Coverage) |
| `Branch` | Tổng số nhánh (mỗi `if` có 2 nhánh: đúng/sai) |
| `BrPart` | Số nhánh chỉ mới chạy **một chiều** (Branch Coverage chưa đủ) |
| `Cover` | Độ phủ gộp câu lệnh và nhánh |
| `Missing` | `115` = dòng 115 chưa chạy; `40->43` = từ dòng 40 chưa từng nhảy sang dòng 43 |

Kết quả khi bàn giao: tổng **99%** (xem `COVERAGE_REPORT.txt`). Phần chưa phủ:

- `app/__init__.py` dòng 115: trình xử lý lỗi HTTP 400 chung (`@app.errorhandler(400)`); các lỗi 400 thực tế trong ứng dụng (CSRF, dữ liệu sai) đã có xử lý riêng và được test.
- `app/__init__.py` nhánh `40->43`: nhánh gọi `create_app()` **không** truyền `overrides`.

> **Lưu ý khi bảo vệ:** coverage 100% không có nghĩa là hết lỗi; nó chỉ cho biết dòng/nhánh nào đã được chạy. Vì vậy dự án có thêm bước kiểm tra đột biến (mục 8) để chứng minh test thực sự *phát hiện* được lỗi logic.

## 8. Kiểm tra đột biến (chứng minh test không "giả")

```powershell
python scripts/mutation_check.py
```

Script sao chép dự án sang thư mục tạm, cố ý làm hỏng từng dòng nghiệp vụ quan trọng (ví dụ: doanh thu tính cả đơn chưa hoàn thành, bỏ kiểm tra quyền sở hữu đơn, bỏ rollback...) rồi chạy pytest. Test phải **fail** thì lỗi mới được coi là phát hiện. Dự án gốc không bị sửa. Khi bàn giao: **10/10 đột biến bị phát hiện**.

## 9. Cấu trúc thư mục test

```text
tests/
├── conftest.py              fixture dùng chung, factory tạo dữ liệu, hàm đăng nhập
├── test_auth_register.py    UC-01        test_auth_login.py     UC-02
├── test_auth_logout.py      UC-03        test_book_catalog.py   UC-04
├── test_book_search.py      UC-05        test_book_detail.py    UC-06
├── test_cart.py             UC-07        test_order_checkout.py UC-08
├── test_order_history.py    UC-09        test_admin_category.py UC-10
├── test_admin_book.py       UC-11        test_admin_customer.py UC-12
├── test_admin_order.py      UC-13        test_admin_statistics.py UC-14
├── test_api.py              HTTP, CSRF, lỗi, API, phân quyền tổng hợp
├── test_error_branches.py   nhánh lỗi bổ sung
└── test_helpers.py, test_seed.py
```

## 10. Xử lý sự cố khi chạy test

| Hiện tượng | Nguyên nhân / cách xử lý |
|---|---|
| `ModuleNotFoundError: No module named 'app'` | Chạy `pytest` ở thư mục gốc dự án (có `pytest.ini`), không chạy trong `tests\` |
| `pytest : The term 'pytest' is not recognized` | Chưa kích hoạt venv, hoặc dùng `python -m pytest` |
| Test chạy chậm | Bình thường vài giây; mật khẩu trong test dùng băm nhẹ (`conftest.py`), ứng dụng thật dùng scrypt |
