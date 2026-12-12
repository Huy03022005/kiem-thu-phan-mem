"""UC-14: Thống kê doanh thu và xuất Excel.

Quy tắc kiểm thử: doanh thu thực tế CHỈ tính đơn COMPLETED.
"""
import io

import pytest
from openpyxl import load_workbook

from app.services import statistics_service


@pytest.fixture
def sample_orders(make_user, make_book, make_order):
    """4 đơn, mỗi trạng thái một đơn, tổng tiền lần lượt 100k, 200k, 300k, 400k."""
    user = make_user("khach", full_name="Khách Hàng")
    book = make_book(price=100000, stock=50)
    return {
        "PENDING": make_order(user, [(book, 1)], "PENDING", "2026-12-01 10:00:00"),
        "SHIPPING": make_order(user, [(book, 2)], "SHIPPING", "2026-12-02 10:00:00"),
        "COMPLETED": make_order(user, [(book, 3)], "COMPLETED", "2026-12-03 10:00:00"),
        "CANCELLED": make_order(user, [(book, 4)], "CANCELLED", "2026-12-04 10:00:00"),
    }


def test_dashboard_stats_on_empty_database(db):
    stats = statistics_service.get_dashboard_stats(db)
    assert (stats["total_books"], stats["total_orders"], stats["revenue"]) == (0, 0, 0)


def test_revenue_counts_only_completed_orders(db, sample_orders):
    stats = statistics_service.get_dashboard_stats(db)
    assert stats["total_books"] == 1 and stats["total_orders"] == 4
    assert stats["revenue"] == 300000  # không cộng PENDING, SHIPPING, CANCELLED
    assert stats["orders_by_status"] == {"PENDING": 1, "SHIPPING": 1, "COMPLETED": 1, "CANCELLED": 1}


def test_revenue_sums_multiple_completed_orders(db, make_user, make_book, make_order):
    user, book = make_user(), make_book(price=50000)
    make_order(user, [(book, 1)], "COMPLETED")
    make_order(user, [(book, 2)], "COMPLETED")
    assert statistics_service.get_dashboard_stats(db)["revenue"] == 150000


def test_revenue_updates_when_status_changes(db, sample_orders):
    from app.services import admin_service

    admin_service.update_order_status(db, sample_orders["SHIPPING"].id, "COMPLETED")
    assert statistics_service.get_dashboard_stats(db)["revenue"] == 500000


def test_export_rows_have_five_columns_in_spec_order(db, sample_orders):
    rows = statistics_service.build_export_rows(db)
    assert len(rows) == 4 and all(len(r) == 5 for r in rows)
    completed = next(r for r in rows if r[4] == "COMPLETED")
    assert completed == [sample_orders["COMPLETED"].id, "Khách Hàng", "2026-12-03 10:00:00", 300000, "COMPLETED"]


def test_export_xlsx_is_a_valid_workbook(db, sample_orders):
    workbook = load_workbook(io.BytesIO(statistics_service.export_orders_to_xlsx(db).read()))
    sheet = workbook.active
    assert [c.value for c in sheet[1]] == ["Mã đơn hàng", "Khách hàng", "Ngày đặt", "Tổng tiền (VND)", "Trạng thái"]
    assert sheet.max_row == 5  # 1 dòng tiêu đề + 4 đơn


def test_export_xlsx_with_no_orders_has_only_header(db):
    sheet = load_workbook(io.BytesIO(statistics_service.export_orders_to_xlsx(db).read())).active
    assert sheet.max_row == 1


def test_status_label():
    assert statistics_service.status_label("COMPLETED") == "Hoàn thành"
    assert statistics_service.status_label("KHONG_CO") == "KHONG_CO"


# ---------------------------------------------------------------- route
def test_dashboard_page_shows_three_kpis(admin_client, sample_orders):
    html = admin_client.get("/admin/dashboard").get_data(as_text=True)
    assert 'id="kpi-books">1<' in html and 'id="kpi-orders">4<' in html and 'id="kpi-revenue">300.000' in html


def test_export_excel_route_returns_xlsx_attachment(admin_client, sample_orders):
    response = admin_client.get("/admin/export-excel")
    assert response.status_code == 200
    assert response.mimetype == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    assert "attachment" in response.headers["Content-Disposition"] and ".xlsx" in response.headers["Content-Disposition"]
    assert load_workbook(io.BytesIO(response.data)).active.max_row == 5


@pytest.mark.parametrize("path", ["/admin/dashboard", "/admin/export-excel"])
def test_statistics_routes_are_admin_only(client, user_client, path):
    assert client.get(path).status_code == 302  # Guest => đăng nhập
    assert user_client.get(path).status_code == 403  # USER => cấm


def test_admin_root_redirects_to_dashboard(admin_client):
    assert admin_client.get("/admin/").headers["Location"].endswith("/admin/dashboard")
