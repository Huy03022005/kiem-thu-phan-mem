import time

from selenium.webdriver.common.by import By

from blackbox_tests.common import BrowserContext


def run(ctx: BrowserContext):
    ctx.admin_login()
    assert ctx.driver.find_element(By.ID, "kpi-books").text.isdigit()
    assert ctx.driver.find_element(By.ID, "kpi-orders").text.isdigit()
    ctx.driver.find_element(By.LINK_TEXT, "Xuất báo cáo Excel").click()
    download = ctx.download_path / "bao_cao_don_hang.xlsx"
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline and (
        not download.exists() or list(ctx.download_path.glob("*.crdownload"))
    ):
        time.sleep(0.1)
    assert download.is_file(), "Không tải được file bao_cao_don_hang.xlsx"
    assert download.stat().st_size > 0


CASE = {
    "id": "UC-14",
    "feature": "Thống kê và xuất Excel",
    "steps": "Mở dashboard, kiểm tra KPI và tải báo cáo.",
    "expected": "KPI hiển thị; tệp báo cáo .xlsx được tải về.",
    "run": run,
}


if __name__ == "__main__":
    from scripts.blackbox_selenium import run_cases

    raise SystemExit(run_cases([CASE]))
