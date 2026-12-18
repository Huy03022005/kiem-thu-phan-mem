from selenium.webdriver.common.by import By
from selenium.webdriver.support.expected_conditions import (
    invisibility_of_element_located,
    presence_of_element_located,
)
from selenium.webdriver.support.ui import Select

from blackbox_tests.common import BrowserContext


def run(ctx: BrowserContext):
    ctx.admin_login()
    ctx.go("/admin/books/create")
    ctx.fill("title", "Sách Selenium")
    ctx.fill("author", "Tác giả Selenium")
    Select(ctx.driver.find_element(By.NAME, "category_id")).select_by_visible_text(
        "Văn học Việt Nam"
    )
    ctx.fill("price", "123000")
    ctx.fill("stock", "9")
    ctx.fill("description", "Mô tả sách kiểm thử")
    ctx.submit("Lưu")
    row = ctx.wait.until(
        presence_of_element_located(
            (By.XPATH, "//tr[td[normalize-space()='Sách Selenium']]")
        )
    )
    row.find_element(By.LINK_TEXT, "Sửa").click()
    ctx.fill("title", "Sách Selenium đã sửa")
    ctx.submit("Lưu")
    row = ctx.wait.until(
        presence_of_element_located(
            (By.XPATH, "//tr[td[normalize-space()='Sách Selenium đã sửa']]")
        )
    )
    row.find_element(By.XPATH, ".//button[normalize-space()='Xóa']").click()
    ctx.driver.switch_to.alert.accept()
    ctx.wait.until(
        invisibility_of_element_located(
            (By.XPATH, "//tr[td[normalize-space()='Sách Selenium đã sửa']]")
        )
    )
    assert "Sách Selenium đã sửa" not in ctx.body_text()


CASE = {
    "id": "UC-11",
    "feature": "Quản lý sách",
    "steps": "Tạo, sửa và xóa một sách mới bằng khu quản trị.",
    "expected": "Các thao tác CRUD hoàn tất và phản ánh trên danh sách.",
    "run": run,
}


if __name__ == "__main__":
    from scripts.blackbox_selenium import run_cases

    raise SystemExit(run_cases([CASE]))
