from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from blackbox_tests.common import BrowserContext


def run(ctx: BrowserContext):
    ctx.admin_login()
    ctx.go("/admin/customers")
    ctx.fill("q", "user1")
    ctx.submit("Tìm")
    ctx.wait.until(
        EC.presence_of_element_located((By.XPATH, "//td[normalize-space()='user1']"))
    )
    assert "user1@bookshop.vn" in ctx.body_text()


CASE = {
    "id": "UC-12",
    "feature": "Quản lý khách hàng",
    "steps": "Tìm khách hàng theo tên đăng nhập.",
    "expected": "Danh sách trả về khách hàng khớp từ khóa.",
    "run": run,
}


if __name__ == "__main__":
    from scripts.blackbox_selenium import run_cases

    raise SystemExit(run_cases([CASE]))
