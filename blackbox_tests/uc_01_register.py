from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from blackbox_tests.common import BrowserContext


def run(ctx: BrowserContext):
    ctx.go("/auth/register")
    ctx.fill("username", "selenium_user")
    ctx.fill("full_name", "Người dùng Selenium")
    ctx.fill("email", "selenium@example.com")
    ctx.fill("password", "Selenium123")
    ctx.fill("confirm_password", "Selenium123")
    ctx.submit("Đăng ký")
    ctx.wait.until(EC.url_contains("/auth/login"))
    assert "Đăng ký thành công" in ctx.body_text()


CASE = {
    "id": "UC-01",
    "feature": "Đăng ký",
    "steps": "Đăng ký tài khoản USER hợp lệ.",
    "expected": "Chuyển tới trang đăng nhập và hiển thị thông báo thành công.",
    "run": run,
}


if __name__ == "__main__":
    from scripts.blackbox_selenium import run_cases

    raise SystemExit(run_cases([CASE]))
