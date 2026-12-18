from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from blackbox_tests.common import BrowserContext


def run(ctx: BrowserContext):
    ctx.login()
    ctx.wait.until(
        EC.presence_of_element_located((By.LINK_TEXT, "Nguyễn Văn An"))
    )
    assert "Nguyễn Văn An" in ctx.body_text()


CASE = {
    "id": "UC-02",
    "feature": "Đăng nhập",
    "steps": "Đăng nhập bằng tài khoản USER mẫu.",
    "expected": "Hiển thị tên người dùng đã đăng nhập.",
    "run": run,
}


if __name__ == "__main__":
    from scripts.blackbox_selenium import run_cases

    raise SystemExit(run_cases([CASE]))
