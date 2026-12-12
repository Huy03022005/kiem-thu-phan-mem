"""UC-12: Quản lý khách hàng (chỉ ADMIN, phân trang, tìm kiếm, không lộ mật khẩu)."""
from app.services import admin_service


def test_customer_list_excludes_admins(db, make_user):
    make_user("khach1")
    make_user("quantri", role="ADMIN")
    names = [c["username"] for c in admin_service.list_customers(db)["customers"]]
    assert names == ["khach1"]


def test_customer_list_never_exposes_password_or_token(db, make_user):
    make_user("khach1")
    customer = admin_service.list_customers(db)["customers"][0]
    assert "password_hash" not in customer and "session_token" not in customer


def test_customer_search_by_name_username_and_email(db, make_user):
    make_user("an_nguyen", email="an@mail.com", full_name="Nguyễn Văn An")
    make_user("binh_tran", email="binh@shop.vn", full_name="Trần Thị Bình")
    search = lambda kw: [c["username"] for c in admin_service.list_customers(db, keyword=kw)["customers"]]  # noqa: E731
    assert search("nguyễn") == ["an_nguyen"]  # theo họ tên, không phân biệt hoa/thường
    assert search("NGUYỄN VĂN") == ["an_nguyen"]
    assert search("binh_t") == ["binh_tran"]  # theo username
    assert search("@shop.vn") == ["binh_tran"]  # theo email
    assert search("không ai cả") == []


def test_customer_search_treats_wildcards_literally(db, make_user):
    make_user("khach1")
    assert admin_service.list_customers(db, keyword="%")["customers"] == []


def test_customer_pagination(db, make_user):
    for i in range(12):
        make_user(f"khach{i:02d}")
    page1 = admin_service.list_customers(db, page=1, per_page=5)
    page3 = admin_service.list_customers(db, page=3, per_page=5)
    assert len(page1["customers"]) == 5 and page1["pagination"]["pages"] == 3 and len(page3["customers"]) == 2


def test_customer_page_requires_admin(client, user_client):
    assert client.get("/admin/customers").status_code == 302
    assert user_client.get("/admin/customers").status_code == 403


def test_customer_page_renders_and_hides_password_hash(admin_client, make_user, db):
    make_user("khach1", full_name="Khách Một")
    stored_hash = db.execute("SELECT password_hash FROM users WHERE username = 'khach1'").fetchone()[0]
    html = admin_client.get("/admin/customers").get_data(as_text=True)
    assert "Khách Một" in html and "khach1@example.com" in html
    assert stored_hash not in html and "pbkdf2" not in html


def test_customer_page_search_query(admin_client, make_user):
    make_user("tim_thay")
    make_user("khong_khop")
    html = admin_client.get("/admin/customers?q=tim_").get_data(as_text=True)
    assert "tim_thay" in html and "khong_khop" not in html
