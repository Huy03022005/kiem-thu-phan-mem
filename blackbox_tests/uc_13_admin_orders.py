from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from blackbox_tests.common import BrowserContext


def run(ctx: BrowserContext):
    ctx.admin_login()
    ctx.go("/admin/orders")
    ctx.select_value(ctx.driver.find_element(By.NAME, "status"), "PENDING")
    ctx.submit("Lọc")
    row = ctx.wait.until(
        EC.presence_of_element_located(
            (
                By.XPATH,
                "//tr[.//span[contains(@class,'badge') and normalize-space()='Chờ xử lý']]",
            )
        )
    )
    ctx.select_value(row.find_element(By.NAME, "status"), "SHIPPING")
    row.find_element(By.XPATH, ".//button[normalize-space()='Lưu']").click()
    ctx.wait.until(EC.presence_of_element_located((By.CLASS_NAME, "alert-success")))
    assert "Đã cập nhật trạng thái đơn hàng" in ctx.body_text()


CASE = {
    "id": "UC-13",
    "feature": "Quản lý đơn hàng",
    "steps": "Lọc đơn chờ xử lý và chuyển trạng thái sang đang giao.",
    "expected": "Danh sách được lọc và trạng thái đơn được cập nhật.",
    "run": run,
}


if __name__ == "__main__":
    from scripts.blackbox_selenium import run_cases

    raise SystemExit(run_cases([CASE]))
