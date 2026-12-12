# Kiểm thử hộp trắng (White-box Testing) – BOOKSHOP

Mọi đoạn mã trích dẫn, số liệu và tên test trong tài liệu này được lấy trực tiếp từ dự án (đoạn mã được trích tự động từ mã nguồn), không viết tay theo trí nhớ.

---

## Phần 1: Tổng quan

### 1.1. Kiểm thử hộp trắng là gì?

Kiểm thử hộp trắng là kỹ thuật kiểm thử **dựa trên cấu trúc bên trong của mã nguồn**: người kiểm thử đọc code, xác định các câu lệnh, điều kiện `if/else`, vòng lặp, ngoại lệ, rồi thiết kế dữ liệu vào sao cho **mỗi phần của cấu trúc đó đều được thực thi và được kiểm tra kết quả**. Ngược lại, kiểm thử hộp đen chỉ nhìn vào đầu vào/đầu ra theo đặc tả.

### 1.2. Mục tiêu kiểm thử

1. Mọi câu lệnh của hàm nghiệp vụ được chạy ít nhất một lần (Statement Coverage).
2. Mọi quyết định `if` được chạy cả hai chiều đúng/sai (Branch Coverage).
3. Mỗi điều kiện con trong biểu thức `and`/`or` được thử cả `True` và `False` (Condition Coverage).
4. Các đường đi logic quan trọng qua một hàm được kiểm tra (Path Testing).
5. Mọi tình huống phát sinh ngoại lệ đều được xử lý đúng và **dữ liệu không bị hỏng** (Exception Testing, kiểm tra rollback).
6. Test phải thật sự phát hiện được lỗi, không chỉ "chạy qua" dòng code (xem kiểm tra đột biến ở Phần 9).

### 1.3. Công cụ sử dụng

| Công cụ | Vai trò |
|---|---|
| `pytest` | Chạy test, `parametrize` để thử nhiều bộ dữ liệu, fixture tạo database tạm |
| `pytest-cov` / `coverage.py` (`--cov-branch`) | Đo Statement và Branch Coverage |
| `monkeypatch` | Giả lập lỗi (lỗi SQLite, kho hết hàng giữa chừng) để kiểm thử nhánh ngoại lệ |
| Flask Test Client | Kiểm thử tích hợp tầng HTTP (phân quyền, CSRF, mã lỗi) |
| `radon` (tùy chọn, dùng để tính) | Độ phức tạp cyclomatic của các hàm được chọn làm ví dụ |
| `scripts/mutation_check.py` | Kiểm tra đột biến thủ công |

---

## Phần 2: Phân tích cấu trúc chương trình

### 2.1. Các lớp và luồng xử lý dữ liệu

```text
Trình duyệt ── HTTP ──▶ routes/*.py ──▶ services/*.py ──▶ repositories/*.py ──▶ SQLite
                         │ chỉ đọc request,   │ toàn bộ nghiệp vụ,       │ chỉ truy vấn SQL
                         │ gọi service,       │ ném AppError khi vi phạm │ tham số hóa (dấu ?)
                         │ render/flash       ▼
                         ▼              utils/validators.py (trả True/False)
                  templates/*.html
```

| Lớp | Thư mục | Trách nhiệm | Cách kiểm thử |
|---|---|---|---|
| Route | `app/routes/` | Nhận request, gọi service, chuyển lỗi thành thông báo/redirect | Flask Test Client (tích hợp) |
| Service | `app/services/` | Quy tắc nghiệp vụ, giao dịch, ném ngoại lệ | Gọi trực tiếp hàm với `db` thật (SQLite tạm) hoặc mock repository |
| Repository | `app/repositories/` | Câu lệnh SQL tham số hóa, **không commit** | Qua service; test riêng các hàm có điều kiện (`decrease_stock`, `_build_filter`) |
| Validator | `app/utils/validators.py` | Kiểm tra đầu vào, trả `True`/`False`, không ném lỗi | `parametrize` theo từng biên giá trị |
| Helper | `app/utils/helpers.py` | Chuẩn hóa chuỗi, phân trang, lưu ảnh, redirect an toàn | `parametrize` |
| Model | `app/models/` | `dataclass` ánh xạ dòng dữ liệu | Qua service |

Vì service nhận `db` làm tham số và gọi repository qua tên module (`user_repository.get_by_username(...)`), test có thể thay repository bằng hàm giả bằng `monkeypatch.setattr` – đây là điểm thiết kế để phục vụ kiểm thử hộp trắng.

### 2.2. Các hàm nghiệp vụ quan trọng

| Hàm | File | Độ phức tạp (radon) | Dùng làm ví dụ ở |
|---|---|---|---|
| `validate_book_price` | `app/utils/validators.py` | B (8) | Phần 4 |
| `add_to_cart` | `app/services/cart_service.py` | A (5) | Phần 5 |
| `authenticate`, `validate_quantity`, `register_user` | `auth_service.py`, `validators.py` | B (6) / B (6) / B (8) | Phần 6 |
| `create_order` | `app/services/order_service.py` | C (11) | Phần 7, 8 |
| `update_order_status` | `app/services/admin_service.py` | B (6) | Phần 7, 8 |

(Độ phức tạp = số quyết định + 1. Ví dụ `A (5)` nghĩa là xếp hạng A, có 5 đường độc lập.)

---

## Phần 3: Kiểm thử từng Use Case

Quy ước tên test: `file::tên_test`. Nhiều test dùng `pytest.mark.parametrize` nên một tên test bao gồm nhiều ca dữ liệu.

### UC-01: Đăng ký tài khoản
- **File code:** `app/services/auth_service.py`, `app/utils/validators.py`, `app/routes/auth_routes.py`
- **Hàm kiểm thử:** `register_user`, `validate_registration_data`, `validate_username`, `validate_email`, `validate_password`
- **Điều kiện:** `requested_role and role != "USER"`; `if errors` (định dạng); `username` trùng; `email` trùng; `except sqlite3.IntegrityError`; trong `validate_registration_data`: nhánh `elif password != confirm_password` chỉ chạy khi mật khẩu đã hợp lệ.
- **Nhánh logic:** từ chối vai trò → lỗi định dạng → trùng dữ liệu → lưu thành công / IntegrityError (rollback).

| Trường hợp | Kết quả mong đợi | Test (`tests/test_auth_register.py`) |
|---|---|---|
| Dữ liệu hợp lệ | Có dòng mới, `role='USER'`, mật khẩu đã băm | `test_register_success_saves_hashed_password_and_role_user` |
| Username trùng (khác hoa/thường) | `ConflictError`, không thêm dòng | `test_register_duplicate_username_is_case_insensitive` |
| Email trùng | `ConflictError` trường `email` | `test_register_duplicate_email` |
| Xác nhận mật khẩu không khớp | `ValidationError` trường `confirm_password` | `test_register_password_mismatch` |
| Mật khẩu yếu | Chỉ báo lỗi `password` | `test_register_weak_password_reports_only_password_error` |
| Để trống/ sai định dạng | `ValidationError`, database không đổi | `test_register_empty_or_invalid_input` |
| Cố đăng ký ADMIN | Bị từ chối, không tạo user | `test_register_requested_role_condition_coverage`, `test_register_post_cannot_self_assign_admin`, `test_user_cannot_escalate_role_through_any_form_field` (trong `test_api.py`) |
| Hai request đăng ký cùng lúc | `IntegrityError` → `ConflictError`, đã rollback | `test_register_race_condition_integrity_error_is_converted_and_rolled_back` |

### UC-02: Đăng nhập hệ thống
- **File code:** `app/services/auth_service.py`, `app/routes/auth_routes.py`
- **Hàm kiểm thử:** `authenticate`, `issue_session_token`, `get_user_from_session`, `is_safe_redirect_target`
- **Điều kiện:** `not username or not password`; `user is None or not verify_password(...)`; `not user.is_active`; trong `get_user_from_session`: thiếu id/token, user không tồn tại/bị khóa/đã đăng xuất, `compare_digest` sai.
- **Nhánh logic:** ValidationError / AuthenticationError (sai thông tin, cùng một thông báo) / AuthenticationError (bị khóa) / trả `User`.

| Trường hợp | Kết quả mong đợi | Test (`tests/test_auth_login.py`) |
|---|---|---|
| USER, ADMIN đúng mật khẩu | Trả `User`; ADMIN chuyển tới dashboard | `test_authenticate_success_for_user`, `test_authenticate_success_for_admin`, `test_login_admin_redirects_to_dashboard` |
| Sai mật khẩu / tài khoản không tồn tại | Cùng thông báo (chống dò tài khoản) | `test_authenticate_wrong_password`, `test_authenticate_unknown_user_gives_same_message_as_wrong_password` |
| Username/mật khẩu rỗng | `ValidationError` | `test_authenticate_empty_fields_raise_validation_error` |
| Tài khoản bị vô hiệu hóa | `AuthenticationError`, chỉ báo "vô hiệu hóa" khi mật khẩu đúng | `test_authenticate_inactive_account_rejected_only_after_correct_password` |
| Kiểm tra phiên | Hợp lệ / token sai / thiếu / user bị khóa đều xử lý đúng | `test_get_user_from_session_paths` |
| Chuyển hướng `next` độc hại | Bỏ qua, về trang chủ | `test_login_ignores_unsafe_next_parameter`, `test_is_safe_redirect_target` |
| Giỏ hàng của khách sau đăng nhập | Được giữ lại | `test_guest_cart_survives_login` |

### UC-03: Đăng xuất hệ thống
- **File code:** `app/services/auth_service.py` (`revoke_session`), `app/routes/auth_routes.py` (`logout`)
- **Điều kiện:** `g.current_user is not None` (Guest đăng xuất vẫn an toàn).
- **Trọng tâm:** token phiên trong database bị xóa nên **cookie cũ không dùng lại được**.

| Trường hợp | Kết quả mong đợi | Test (`tests/test_auth_logout.py`) |
|---|---|---|
| Đăng xuất | Redirect `/`, session sạch | `test_logout_redirects_home_and_clears_session` |
| Token trong DB | Về `NULL` | `test_logout_revokes_token_in_database` |
| Dùng lại cookie đã sao chép | Bị chuyển về trang đăng nhập | `test_old_session_cookie_cannot_be_reused_after_logout` |
| Đăng nhập nơi khác | Phiên cũ mất hiệu lực | `test_new_login_invalidates_previous_session_of_same_account` |
| Giỏ hàng, trang admin sau khi đăng xuất | Giỏ bị xóa; admin bị chặn | `test_logout_clears_cart`, `test_admin_pages_blocked_after_logout` |

### UC-04: Duyệt sách theo danh mục và trang chủ
- **File code:** `app/services/book_service.py` (`get_catalog_page`), `app/utils/helpers.py` (`paginate`)
- **Điều kiện:** `category_id is not None`; `category is None` → `NotFoundError`; trong `paginate`: `per_page < 1`, `not isinstance(page, int) or page < 1`, `page > pages`.

| Trường hợp | Kết quả mong đợi | Test (`tests/test_book_catalog.py`) |
|---|---|---|
| Không lọc | Sách mới nhất trước | `test_catalog_without_category_returns_newest_first` |
| Lọc theo danh mục | Chỉ sách của danh mục | `test_catalog_filters_by_category` |
| Danh mục không tồn tại | `NotFoundError` / HTTP 404 | `test_catalog_unknown_category_raises_not_found`, `test_category_page_unknown_id_returns_404` |
| Phân trang và biên | Trang <1, quá cuối, không phải số, `per_page=0` | `test_paginate` (9 ca), `test_catalog_pagination_splits_pages_correctly`, `test_catalog_page_out_of_range_falls_back_to_last_page` |

### UC-05: Tìm kiếm sách
- **File code:** `app/services/book_service.py` (`search_books`), `app/repositories/book_repository.py` (`_build_filter`), `app/db.py` (`_py_lower`), `app/utils/helpers.py` (`escape_like`)
- **Điều kiện:** `not keyword` (bỏ qua database); cắt từ khóa quá 100 ký tự; `_build_filter`: `category_id is not None`, `if keyword`, có/không có `WHERE`.

| Trường hợp | Kết quả mong đợi | Test (`tests/test_book_search.py`) |
|---|---|---|
| Theo tiêu đề / tác giả | Đúng sách | `test_search_by_title`, `test_search_by_author` |
| Hoa/thường, tiếng Việt, chữ Đ | Không phân biệt | `test_search_is_case_insensitive_for_vietnamese`, `test_search_handles_d_with_stroke` |
| Dấu dạng tổ hợp (NFD) | Vẫn khớp | `test_search_accepts_decomposed_unicode_input` |
| Từ khóa rỗng | `is_empty_keyword=True`, không truy vấn | `test_search_empty_keyword_branch_skips_database` |
| Không có kết quả | Danh sách rỗng | `test_search_no_results` |
| SQL Injection | Coi là chuỗi thường, bảng còn nguyên | `test_search_sql_injection_is_treated_as_plain_text` |
| `%`, `_` | Là ký tự thường, không phải ký tự đại diện | `test_search_percent_is_literal_not_wildcard`, `test_escape_like` |
| XSS trong từ khóa | Bị escape khi hiển thị | `test_search_route_escapes_html_in_keyword` |

### UC-06: Xem chi tiết sách
- **File code:** `app/services/book_service.py` (`get_book_detail`)
- **Điều kiện:** `book is None` → `NotFoundError`.

| Trường hợp | Kết quả mong đợi | Test (`tests/test_book_detail.py`) |
|---|---|---|
| Sách tồn tại | Đủ thông tin + sách cùng thể loại (không gồm chính nó) | `test_detail_returns_book_and_related_from_same_category`, `test_detail_page_shows_all_information` |
| ID không tồn tại / không phải số | 404 | `test_detail_unknown_id_raises_not_found`, `test_detail_page_unknown_id_returns_404`, `test_detail_page_non_numeric_id_returns_404` |
| Hết hàng | Không có nút thêm giỏ | `test_detail_page_out_of_stock_disables_purchase` |

### UC-07: Quản lý giỏ hàng
- **File code:** `app/services/cart_service.py`
- **Hàm kiểm thử:** `add_to_cart`, `update_cart_item`, `remove_from_cart`, `calculate_total`, `get_cart_details`
- **Điều kiện `add_to_cart`:** `not validate_quantity(quantity)`; `book is None`; `book.stock <= 0`; `not validate_quantity(new_quantity, max_stock)` (chi tiết ở Phần 5). `update_cart_item`: số lượng hợp lệ; dòng có trong giỏ; sách còn tồn tại; số lượng ≤ tồn kho. `get_cart_details`: `not str(key).isdigit() or not validate_quantity(...)`; `book is None`.

| Trường hợp | Kết quả mong đợi | Test (`tests/test_cart.py`) |
|---|---|---|
| Thêm hợp lệ / cộng dồn | Giỏ mới đúng, không sửa giỏ cũ | `test_add_valid_book`, `test_add_accumulates_existing_quantity_and_does_not_mutate_input` |
| Sách không tồn tại | `NotFoundError` | `test_add_unknown_book`, `test_add_none_book_id` |
| Hết hàng | `InsufficientStockError` | `test_add_out_of_stock_book` |
| Số lượng 0, âm, sai kiểu | `ValidationError` | `test_add_invalid_quantity`, `test_validate_quantity` |
| Vượt tồn kho (kể cả cộng dồn) | `InsufficientStockError` | `test_add_quantity_exceeding_stock`, `test_add_exactly_stock_is_allowed_but_one_more_is_not` |
| Cập nhật / xóa | Đúng; dòng không có → `NotFoundError` | `test_update_*`, `test_remove_item`, `test_remove_missing_item` |
| Tổng tiền | Tính từ giá database | `test_cart_total_is_computed_from_database_prices`, `test_calculate_total` |
| Giỏ bị sửa cookie | Dòng sai bị bỏ qua | `test_cart_details_skip_tampered_and_deleted_entries` |
| Guest dùng giỏ | Hoạt động qua session | `test_guest_can_add_to_cart` và các test route |

### UC-08: Đặt hàng và nhập thông tin giao hàng
- **File code:** `app/services/order_service.py` (`validate_checkout_info`, `create_order`), `app/repositories/book_repository.py` (`decrease_stock`)
- **Điều kiện:** thông tin giao hàng hợp lệ; `not cart`; `db.in_transaction`; khóa/số lượng giỏ hợp lệ; `book is None`; số lượng ≤ tồn kho; `decrease_stock` trả `False`; `except BaseException` → rollback. Danh sách đường đi đầy đủ ở Phần 7.

| Trường hợp | Kết quả mong đợi | Test (`tests/test_order_checkout.py`) |
|---|---|---|
| Thành công | Đơn `PENDING`, tổng tiền đúng từ giá DB, chi tiết lưu giá tại thời điểm mua, kho giảm | `test_create_order_success_persists_everything`, `test_create_order_snapshot_price_is_unaffected_by_later_price_change` |
| Giỏ rỗng / thông tin sai | `ValidationError`, database không đổi | `test_create_order_empty_cart`, `test_create_order_invalid_info_does_not_touch_database` |
| Thiếu hàng, sách bị xóa, giỏ bị sửa | Từ chối, không đơn, kho giữ nguyên | `test_create_order_insufficient_stock`, `test_create_order_book_no_longer_exists`, `test_create_order_rejects_tampered_cart` |
| Dòng 1 hợp lệ, dòng 2 thiếu hàng | Rollback cả hai dòng | `test_create_order_rolls_back_all_lines_when_a_later_line_fails` |
| Lỗi SQLite giữa chừng (mock) | Rollback đơn + kho | `test_database_error_midway_rolls_back_order_and_stock` |
| Mất hàng do tranh chấp (mock) | Hủy toàn bộ đơn | `test_lost_race_on_stock_update_rolls_back` |
| Client gửi giá/tổng tiền giả | Bị bỏ qua | `test_checkout_post_ignores_price_and_total_sent_by_client` |
| Chưa đăng nhập / giỏ rỗng | Chuyển hướng | `test_checkout_requires_login`, `test_checkout_with_empty_cart_redirects_to_cart` |

### UC-09: Xem lịch sử và chi tiết đơn hàng
- **File code:** `app/services/order_service.py` (`get_user_orders`, `get_order_detail_for_user`)
- **Điều kiện:** `order is None` → `NotFoundError`; `order.user_id != user.id` → `PermissionDeniedError`.

| Trường hợp | Kết quả mong đợi | Test (`tests/test_order_history.py`) |
|---|---|---|
| Danh sách | Chỉ đơn của mình, mới nhất trước, có phân trang | `test_user_orders_contains_only_own_orders_newest_first`, `test_user_orders_pagination` |
| Xem đơn của người khác | `PermissionDeniedError` / HTTP 403 | `test_order_detail_of_another_user_is_forbidden`, `test_user_cannot_open_someone_elses_order` |
| Đơn không tồn tại | 404 | `test_order_detail_not_found`, `test_order_detail_unknown_id_returns_404` |
| Chưa đăng nhập | Chuyển tới đăng nhập | `test_history_pages_require_login` |
| Sách đã bị xóa | Chi tiết đơn vẫn đọc được | `test_order_detail_still_readable_after_book_is_deleted` |

### UC-10: Quản lý danh mục sách
- **File code:** `app/services/admin_service.py` (`_clean_category`, `create_category`, `update_category`, `delete_category`)
- **Điều kiện:** tên hợp lệ (1–100 ký tự); mô tả ≤ 500; trùng tên (`exclude_id` khi sửa); danh mục không tồn tại; `category.book_count > 0` → không xóa.

| Trường hợp | Kết quả mong đợi | Test (`tests/test_admin_category.py`) |
|---|---|---|
| Thêm / sửa hợp lệ | Lưu đúng | `test_create_category`, `test_update_category_name_and_description` |
| Tên rỗng/quá dài | `ValidationError` | `test_create_category_invalid_name` |
| Trùng tên (kể cả khác hoa/thường tiếng Việt) | `ConflictError` | `test_create_category_duplicate_name_ignores_case_and_diacritic_case` |
| Sửa giữ nguyên tên | Cho phép | `test_update_category_keeping_same_name_is_allowed` |
| Xóa danh mục đang có sách | `ConflictError`, danh mục còn nguyên | `test_delete_category_in_use_is_blocked` |
| Phân quyền, dùng GET để xóa | 403 / 405 | `test_user_cannot_create_or_delete_category`, `test_delete_category_does_not_accept_get` |

### UC-11: Quản lý sách
- **File code:** `app/services/admin_service.py` (`clean_book_form`, `create_book`, `update_book`, `delete_book`), `app/utils/helpers.py` (`save_cover_image`), `app/utils/validators.py`
- **Điều kiện:** tiêu đề, tác giả, mô tả; giá (`None` / `validate_book_price`); tồn kho (`None` / `validate_stock`); danh mục tồn tại; `cover_filename is None` giữ ảnh cũ; đuôi ảnh hợp lệ.

| Trường hợp | Kết quả mong đợi | Test (`tests/test_admin_book.py`) |
|---|---|---|
| Thêm / sửa hợp lệ | Lưu đúng, giữ ảnh cũ nếu không tải ảnh mới | `test_create_book_success`, `test_update_book_changes_price_stock_and_keeps_cover` |
| Giá âm, tồn kho âm, không phải số, danh mục sai | `ValidationError`, không lưu | `test_create_book_invalid_fields` (12 ca), `test_validate_book_price`, `test_validate_stock` |
| Gom mọi lỗi một lần | Đủ 5 trường lỗi | `test_clean_book_form_collects_all_errors_at_once` |
| Ảnh bìa | Lưu tên ngẫu nhiên; đuôi lạ bị từ chối | `test_admin_creates_book_with_cover_upload`, `test_admin_create_book_rejects_non_image_upload`, `test_save_cover_image_*` |
| Xóa | Chỉ POST; sách không tồn tại → lỗi | `test_admin_deletes_book_via_post_only`, `test_delete_book_not_found` |

### UC-12: Quản lý khách hàng
- **File code:** `app/services/admin_service.py` (`list_customers`), `app/repositories/user_repository.py` (`_customer_filter`)
- **Điều kiện:** `if keyword` (thêm điều kiện LIKE trên họ tên, username, email); luôn lọc `role = 'USER'`.

| Trường hợp | Kết quả mong đợi | Test (`tests/test_admin_customer.py`) |
|---|---|---|
| Loại ADMIN khỏi danh sách | Chỉ USER | `test_customer_list_excludes_admins` |
| Không lộ mật khẩu | Không có `password_hash`/token ở dữ liệu và HTML | `test_customer_list_never_exposes_password_or_token`, `test_customer_page_renders_and_hides_password_hash` |
| Tìm theo tên/username/email | Không phân biệt hoa thường | `test_customer_search_by_name_username_and_email` |
| Phân trang | Đúng số trang | `test_customer_pagination` |
| Phân quyền | Guest 302, USER 403 | `test_customer_page_requires_admin` |

### UC-13: Quản lý đơn hàng
- **File code:** `app/services/admin_service.py` (`update_order_status`, `delete_order`, `list_orders`), `app/models/order.py` (`ALLOWED_TRANSITIONS`)
- **Điều kiện:** trạng thái hợp lệ; đơn tồn tại; `new_status in ALLOWED_TRANSITIONS[order.status]`; `new_status == CANCELLED` (hoàn kho); `order.status in (PENDING, SHIPPING)` khi xóa (hoàn kho); bộ lọc trạng thái lạ bị bỏ qua.

| Trường hợp | Kết quả mong đợi | Test (`tests/test_admin_order.py`) |
|---|---|---|
| Mọi cặp trạng thái (4×4 = 16) | 4 cặp hợp lệ thành công, 12 cặp bị `ConflictError` | `test_status_transition_matrix` |
| Trạng thái sai (`DONE`, rỗng, chuỗi tấn công) | `ValidationError` | `test_update_status_invalid_value` |
| Hủy đơn | Hoàn kho; lỗi giữa chừng thì rollback | `test_cancelling_restores_stock`, `test_status_update_failure_rolls_back_restock` |
| Xóa đơn theo trạng thái | Hoàn kho chỉ với PENDING/SHIPPING; xóa cả chi tiết | `test_delete_order_restock_rule_by_status` |
| USER truy cập quản trị | 403 | `test_user_cannot_access_admin_order_features` |
| Dùng GET để xóa/đổi trạng thái | 405 | `test_admin_deletes_order_via_post_only` |

### UC-14: Thống kê doanh thu và xuất Excel
- **File code:** `app/services/statistics_service.py`, `app/repositories/order_repository.py` (`sum_completed_revenue`)
- **Điều kiện:** doanh thu chỉ lấy `status = 'COMPLETED'`; `COALESCE(..., 0)` khi chưa có đơn.

| Trường hợp | Kết quả mong đợi | Test (`tests/test_admin_statistics.py`) |
|---|---|---|
| Database rỗng | 0 sách, 0 đơn, doanh thu 0 | `test_dashboard_stats_on_empty_database` |
| 4 đơn đủ trạng thái (100k/200k/300k/400k) | Doanh thu = 300.000 (chỉ COMPLETED) | `test_revenue_counts_only_completed_orders` |
| Đổi trạng thái sang COMPLETED | Doanh thu cập nhật | `test_revenue_updates_when_status_changes` |
| Xuất Excel | Mở được bằng openpyxl; 5 cột đúng thứ tự; số dòng đúng | `test_export_rows_have_five_columns_in_spec_order`, `test_export_xlsx_is_a_valid_workbook`, `test_export_excel_route_returns_xlsx_attachment` |
| Phân quyền | Guest 302, USER 403 | `test_statistics_routes_are_admin_only` |

---

## Phần 4: Statement Coverage (bao phủ câu lệnh)

Mục tiêu: **mỗi câu lệnh được chạy ít nhất một lần.** Ví dụ hàm `validate_book_price`:

```python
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
```

| Câu lệnh | Test chạy tới nó (`tests/test_admin_book.py::test_validate_book_price`) |
|---|---|
| `return False` (bước 1: `price is None`) | `price = None` |
| `return False` (bước 2: sai kiểu) | `price = "100"` hoặc `True` |
| `return False` (bước 3: NaN/vô cực) | `price = float("nan")` |
| `return False` (bước 4: `price < 0`) | `price = -1` |
| `return True` | `price = 0`, `1`, `99999.5` |

Chỉ cần 5 test là đủ 100% câu lệnh của hàm này. Nhưng Statement Coverage **chưa đủ**: hãy nhìn dòng điều kiện ở bước 3, `isinstance(price, float) and (math.isnan(price) or math.isinf(price))`. Một test với `nan` chạy hết dòng đó nhưng chưa chứng minh `inf` hay số thực bình thường được xử lý đúng. Vì vậy cần Branch và Condition Coverage ở các phần sau (test thực tế của dự án thử cả `nan` lẫn `inf`).

---

## Phần 5: Branch Coverage (bao phủ nhánh)

Mục tiêu: **mỗi quyết định `if` được chạy cả hướng đúng lẫn sai.** Ví dụ `add_to_cart` (4 quyết định = 8 nhánh):

```python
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
```

| Quyết định | Nhánh `True` – test | Nhánh `False` – test |
|---|---|---|
| D1 `not validate_quantity(quantity)` | `test_add_invalid_quantity` (0, -3, None, "2", 1.5) → `ValidationError` | `test_add_valid_book` |
| D2 `book is None` | `test_add_unknown_book` → `NotFoundError` | `test_add_valid_book` |
| D3 `book.stock <= 0` | `test_add_out_of_stock_book` → `InsufficientStockError` | `test_add_valid_book` |
| D4 `not validate_quantity(new_quantity, max_stock=book.stock)` | `test_add_quantity_exceeding_stock`, `test_add_exactly_stock_is_allowed_but_one_more_is_not` → `InsufficientStockError` | `test_add_exactly_stock_is_allowed_but_one_more_is_not` (lần thêm đủ tồn kho) |

Bằng chứng từ công cụ (`COVERAGE_REPORT.txt`): `app/services/cart_service.py` có 56 câu lệnh, 26 nhánh, **0 câu lệnh sót, 0 nhánh chỉ chạy một chiều**.

---

## Phần 6: Condition Coverage (bao phủ điều kiện)

Mục tiêu: **mỗi điều kiện con trong biểu thức `and` / `or` nhận cả `True` lẫn `False`.** Python dùng đánh giá ngắn mạch (short-circuit), nên phải chọn dữ liệu sao cho điều kiện thứ hai thực sự được tính.

### 6.1. `authenticate`

```python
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
```

| Điều kiện | Giá trị cần thử | Dữ liệu (username, password) | Test |
|---|---|---|---|
| C1 `not username` | `True` | `("", "x")` | `test_authenticate_empty_fields_raise_validation_error` |
| C1 `False`, C2 `not password` `True` | | `("alice", "")` | cùng test |
| C1 `False`, C2 `False` | | `("alice", "Passw0rd1")` | `test_authenticate_success_for_user` |
| C3 `user is None` `True` (C4 không cần tính) | | `("ghost", ...)` | `test_authenticate_unknown_user_gives_same_message_as_wrong_password` |
| C3 `False`, C4 `not verify_password(...)` `True` | | `("alice", "SaiMatKhau1")` | `test_authenticate_wrong_password` |
| C3 `False`, C4 `False` | | `("alice", đúng)` | `test_authenticate_success_for_user` |
| C5 `not user.is_active` `True` / `False` | | tài khoản bị khóa / bình thường | `test_authenticate_inactive_account_rejected_only_after_correct_password` |

### 6.2. `validate_quantity`: điều kiện `max_stock is not None and quantity > max_stock`

```python
def validate_quantity(quantity, max_stock=None):
    """Số lượng mua phải là số nguyên >= 1 và (nếu có) không vượt quá tồn kho ``max_stock``."""
    if isinstance(quantity, bool) or not isinstance(quantity, int):
        return False
    if quantity < 1:
        return False
    if max_stock is not None and quantity > max_stock:
        return False
    return True
```

| `quantity` | `max_stock` | `max_stock is not None` | `quantity > max_stock` | Kết quả | Test |
|---|---|---|---|---|---|
| 1 | `None` | `False` (ngắn mạch) | không tính | `True` | `test_validate_quantity` |
| 5 | 5 | `True` | `False` | `True` | `test_validate_quantity` |
| 6 | 5 | `True` | `True` | `False` | `test_validate_quantity` |

### 6.3. `register_user`: điều kiện `requested_role and normalize_text(requested_role).upper() != "USER"`

| `requested_role` | Vế trái | Vế phải | Hành vi | Test |
|---|---|---|---|---|
| `None`, `""` | `False` | không tính | đăng ký bình thường | `test_register_requested_role_condition_coverage` |
| `"USER"`, `"user"` | `True` | `False` | đăng ký bình thường | cùng test |
| `"ADMIN"`, `"admin"`, `"SUPERUSER"` | `True` | `True` | `ValidationError`, không tạo user | cùng test |

---

## Phần 7: Path Testing (kiểm thử đường đi)

### 7.1. `create_order` – đường đi qua hàm quan trọng nhất

```python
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
```

Độ phức tạp cyclomatic = C (11) nên có tối thiểu 11 đường độc lập; các đường nghiệp vụ chính:

| Đường | Diễn biến | Kết quả | Test |
|---|---|---|---|
| P1 | Thông tin giao hàng sai | `ValidationError` trước khi mở giao dịch | `test_create_order_invalid_info_does_not_touch_database` |
| P2 | Giỏ rỗng | `ValidationError` | `test_create_order_empty_cart` |
| P3 | Giỏ có khóa/số lượng sai | `ValidationError` + rollback | `test_create_order_rejects_tampered_cart` |
| P4 | Sách không còn tồn tại | `NotFoundError` + rollback | `test_create_order_book_no_longer_exists` |
| P5 | Số lượng > tồn kho | `InsufficientStockError` + rollback | `test_create_order_insufficient_stock`, `test_create_order_out_of_stock_book` |
| P5b | Nhiều dòng: dòng 1 đạt, dòng 2 thiếu hàng | rollback toàn bộ | `test_create_order_rolls_back_all_lines_when_a_later_line_fails` |
| P6 | Mọi dòng đạt nhưng `decrease_stock` trả `False` | `InsufficientStockError` + rollback | `test_lost_race_on_stock_update_rolls_back` |
| P7 | Lỗi hệ thống khi ghi chi tiết đơn | `sqlite3.OperationalError` lan ra + rollback | `test_database_error_midway_rolls_back_order_and_stock` |
| P8 | Mọi bước đạt | commit, trả id đơn | `test_create_order_success_persists_everything` |
| P9 | Giao dịch đã được mở sẵn trước khi gọi | bỏ qua `BEGIN IMMEDIATE`, vẫn thành công | `test_create_order_works_when_caller_already_opened_a_transaction` |

### 7.2. `update_order_status` – bảng chuyển trạng thái

```python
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
```

Máy trạng thái (`ALLOWED_TRANSITIONS` trong `app/models/order.py`):

```text
PENDING ──▶ SHIPPING ──▶ COMPLETED   (trạng thái cuối)
   │           │
   └───────────┴──▶ CANCELLED        (trạng thái cuối, hoàn lại tồn kho)
```

Có 4 × 4 = 16 cặp (trạng thái cũ, trạng thái mới). `tests/test_admin_order.py::test_status_transition_matrix` được sinh tự động từ `itertools.product(ORDER_STATUSES, ORDER_STATUSES)` nên **phủ đủ 16 đường**: 4 cặp hợp lệ phải thành công, 12 cặp còn lại (kể cả giữ nguyên trạng thái) phải ném `ConflictError` và trạng thái trong database không đổi.

---

## Phần 8: Exception Testing (kiểm thử ngoại lệ)

Hệ thống ném các ngoại lệ nghiệp vụ trong `app/exceptions.py`; trình xử lý lỗi toàn cục trong `app/__init__.py` chuyển chúng thành trang lỗi HTML (hoặc JSON với đường dẫn `/api/`).

| Ngoại lệ | HTTP | Phát sinh khi | Test tiêu biểu |
|---|---|---|---|
| `ValidationError` | 400 | Dữ liệu sai: đăng ký, giỏ hàng, form sách, thông tin giao hàng, trạng thái đơn | `test_register_empty_or_invalid_input`, `test_create_book_invalid_fields`, `test_update_status_invalid_value` |
| `AuthenticationError` | 401 | Sai mật khẩu, tài khoản bị khóa | `test_authenticate_wrong_password`, `test_login_inactive_user_returns_401` |
| `PermissionDeniedError` / `abort(403)` | 403 | Xem đơn người khác; USER vào khu admin | `test_order_detail_of_another_user_is_forbidden`, `test_all_admin_pages_block_guest_and_user_but_allow_admin` |
| `NotFoundError` | 404 | Danh mục, sách, đơn không tồn tại | `test_catalog_unknown_category_raises_not_found`, `test_detail_unknown_id_raises_not_found` |
| `ConflictError` | 409 | Trùng username/email/tên danh mục; xóa danh mục còn sách; chuyển trạng thái không hợp lệ | `test_register_duplicate_*`, `test_delete_category_in_use_is_blocked`, `test_status_transition_matrix` |
| `InsufficientStockError` | 409 | Số lượng vượt tồn kho hoặc hết hàng | `test_add_quantity_exceeding_stock`, `test_create_order_insufficient_stock` |
| `sqlite3.IntegrityError` | → 409 | Hai request cùng lúc vượt qua kiểm tra trùng; ràng buộc UNIQUE/CHECK | `test_register_race_condition_integrity_error_is_converted_and_rolled_back`, `test_create_category_integrity_error_is_reported_as_conflict`, `test_database_check_constraint_blocks_negative_stock` |
| `sqlite3.OperationalError` (giả lập bằng `monkeypatch`) | 500 | Lỗi ổ đĩa/khóa database giữa giao dịch | `test_database_error_midway_rolls_back_order_and_stock`, `test_status_update_failure_rolls_back_restock`, `test_delete_order_failure_rolls_back_restock` |
| Lỗi không lường trước | 500 | Bất kỳ `Exception` | `test_500_page_hides_internal_details`, `test_500_on_api_is_json` |

Với mọi test lỗi giữa chừng, test **kiểm tra trạng thái database sau lỗi** (không có đơn hàng nửa vời, kho không bị trừ/cộng sai, `db.in_transaction` là `False`) chứ không chỉ kiểm tra ngoại lệ được ném ra. Ví dụ:

```python
def test_database_error_midway_rolls_back_order_and_stock(db, make_user, make_book, monkeypatch):
    """Giả lập lỗi SQLite khi ghi chi tiết đơn: đơn đã INSERT phải bị hoàn tác."""
    user, book = make_user(), make_book(stock=5)

    def boom(*args, **kwargs):
        raise sqlite3.OperationalError("disk I/O error")

    monkeypatch.setattr(order_repository, "add_item", boom)
    with pytest.raises(sqlite3.OperationalError):
        order_service.create_order(db, user.id, {str(book.id): 2}, *INFO)
    assert count(db, "orders") == 0 and stock(db, book) == 5
    assert not db.in_transaction
```

---

## Phần 9: Kết quả kiểm thử

### 9.1. Hướng dẫn chạy

```powershell
pytest                                                    # toàn bộ test
pytest --cov=app --cov-branch --cov-report=term-missing   # kèm Statement + Branch Coverage
pytest --cov=app --cov-branch --cov-report=html           # báo cáo HTML trong htmlcov\
python scripts/mutation_check.py                          # kiểm tra đột biến
pip install radon; radon cc app -s                        # (tùy chọn) xem độ phức tạp cyclomatic
```

### 9.2. Kết quả khi bàn giao (chạy trong môi trường Linux, Python 3.12)

| Hạng mục | Kết quả |
|---|---|
| Số test | **502 test, tất cả qua** |
| Coverage tổng (câu lệnh + nhánh) | **99%** (1.353 câu lệnh, 1 câu lệnh sót; 308 nhánh, 2 nhánh chưa chạy đủ hai chiều) |
| Kiểm tra đột biến | **10/10** lỗi cố ý đều bị test phát hiện |
| Điểm chưa phủ | `app/__init__.py` dòng 115 (trình xử lý lỗi 400 chung) và nhánh `40->43` (`create_app` không có `overrides`) |

Bảng đầy đủ từng file nằm ở `COVERAGE_REPORT.txt`.

### 9.3. Giải thích và giới hạn (trung thực)

- **Coverage cao không bằng không có lỗi.** Con số chỉ cho biết code đã được chạy; việc test có *phát hiện* lỗi hay không được kiểm chứng bằng bước đột biến ở trên. Đột biến chỉ thử 10 lỗi tiêu biểu, không phải toàn bộ.
- **Tranh chấp thật sự giữa nhiều tiến trình** chưa được kiểm thử bằng chạy song song; thay vào đó dùng `monkeypatch` để giả lập tình huống (`decrease_stock` trả `False`, `IntegrityError`).
- **Giao diện** được kiểm tra qua HTML trả về (nội dung, form có CSRF token, thoát ký tự HTML), chưa kiểm thử bằng trình duyệt tự động và chưa xem trực quan trên trình duyệt thật hay trên điện thoại.
- Dự án được chạy thử trên **Linux**; các lệnh PowerShell trong tài liệu theo cú pháp chuẩn của Windows nhưng **chưa được chạy thật trên Windows**.
- Test dùng thuật toán băm mật khẩu nhẹ (PBKDF2 1000 vòng) để chạy nhanh; ứng dụng thật dùng scrypt. Logic băm/kiểm tra mật khẩu vẫn được kiểm thử bằng hàm thật.
