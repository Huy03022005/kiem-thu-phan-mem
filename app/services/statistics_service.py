"""Service thống kê và xuất báo cáo (UC-14)."""
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from app.models.order import STATUS_LABELS
from app.repositories import book_repository, order_repository


def get_dashboard_stats(db):
    """Ba KPI của dashboard + số đơn theo từng trạng thái.

    Doanh thu thực tế chỉ tính đơn COMPLETED.
    """
    return {
        "total_books": book_repository.count_all(db),
        "total_orders": order_repository.count_all(db),
        "revenue": order_repository.sum_completed_revenue(db),
        "orders_by_status": order_repository.count_by_status(db),
    }


def build_export_rows(db):
    """Dữ liệu từng dòng của báo cáo: mã đơn, khách hàng, ngày đặt, tổng tiền, trạng thái."""
    rows = []
    for order in order_repository.list_for_export(db):
        rows.append(
            [order.id, order.customer_name, order.created_at, order.total_amount, order.status]
        )
    return rows


def export_orders_to_xlsx(db):
    """Tạo file Excel (.xlsx) trong bộ nhớ và trả về BytesIO sẵn sàng gửi cho trình duyệt."""
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Don hang"
    headers = ["Mã đơn hàng", "Khách hàng", "Ngày đặt", "Tổng tiền (VND)", "Trạng thái"]
    sheet.append(headers)
    # Định dạng hàng tiêu đề cho dễ đọc.
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="0B2545")
        cell.alignment = Alignment(horizontal="center")
    for row in build_export_rows(db):
        sheet.append(row)
    for column, width in zip("ABCDE", (14, 28, 22, 18, 16)):
        sheet.column_dimensions[column].width = width
    for cell in sheet["D"][1:]:
        cell.number_format = "#,##0"
    stream = BytesIO()
    workbook.save(stream)
    stream.seek(0)
    return stream


def status_label(status):
    """Nhãn tiếng Việt của trạng thái (dùng trong dashboard)."""
    return STATUS_LABELS.get(status, status)
