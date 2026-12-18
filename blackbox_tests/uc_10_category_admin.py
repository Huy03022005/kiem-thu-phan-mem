from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from blackbox_tests.common import BrowserContext


def run(ctx: BrowserContext):
    ctx.admin_login()
    ctx.go("/admin/categories")
    ctx.fill("name", "Danh mục Selenium")
    ctx.fill("description", "Danh mục kiểm thử hộp đen")
    ctx.submit("Thêm")
    row = ctx.wait.until(
        EC.presence_of_element_located(
            (By.XPATH, "//tr[.//input[@value='Danh mục Selenium']]")
        )
    )
    name = row.find_element(By.CSS_SELECTOR, "input[aria-label='Tên danh mục']")
    name.clear()
    name.send_keys("Danh mục Selenium đã sửa")
    row.find_element(By.XPATH, ".//button[normalize-space()='Lưu']").click()
    row = ctx.wait.until(
        EC.presence_of_element_located(
            (By.XPATH, "//tr[.//input[@value='Danh mục Selenium đã sửa']]")
        )
    )
    row.find_element(By.XPATH, ".//button[normalize-space()='Xóa']").click()
    ctx.driver.switch_to.alert.accept()
    ctx.wait.until(
        EC.invisibility_of_element_located(
            (By.XPATH, "//tr[.//input[@value='Danh mục Selenium đã sửa']]")
        )
    )
    assert "Danh mục Selenium đã sửa" not in ctx.body_text()


CASE = {
    "id": "UC-10",
    "feature": "Quản lý danh mục",
    "steps": "Tạo, sửa và xóa một danh mục mới.",
    "expected": "Các thao tác CRUD hoàn tất và phản ánh trên danh sách.",
    "run": run,
}


if __name__ == "__main__":
    from scripts.blackbox_selenium import run_cases

    raise SystemExit(run_cases([CASE]))
