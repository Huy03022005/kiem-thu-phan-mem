from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from blackbox_tests.common import BrowserContext


def run(ctx: BrowserContext):
    ctx.login()
    account = ctx.wait.until(
        EC.element_to_be_clickable((By.LINK_TEXT, "Nguyễn Văn An"))
    )
    account.click()
    logout = ctx.wait.until(
        EC.element_to_be_clickable(
            (By.XPATH, "//button[normalize-space()='Đăng xuất']")
        )
    )
    logout.click()
    ctx.wait.until(EC.presence_of_element_located((By.LINK_TEXT, "Đăng nhập")))
    assert "Nguyễn Văn An" not in ctx.body_text()


CASE = {
    "id": "UC-03",
    "feature": "Đăng xuất",
    "steps": "Đăng xuất từ menu tài khoản.",
    "expected": "Phiên đăng nhập kết thúc, trở về khách vãng lai.",
    "run": run,
}


if __name__ == "__main__":
    from scripts.blackbox_selenium import run_cases

    raise SystemExit(run_cases([CASE]))
