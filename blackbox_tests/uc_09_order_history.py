from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from blackbox_tests.common import BrowserContext


def run(ctx: BrowserContext):
    ctx.login()
    ctx.go("/order/history")
    ctx.wait.until(
        EC.presence_of_element_located(
            (By.XPATH, "//h1[normalize-space()='Đơn hàng của tôi']")
        )
    )
    assert ctx.driver.find_elements(By.LINK_TEXT, "Xem chi tiết")
    ctx.driver.find_element(By.LINK_TEXT, "Xem chi tiết").click()
    ctx.wait.until(
        EC.presence_of_element_located((By.CSS_SELECTOR, "h1.page-title"))
    )
    assert "Đơn hàng #" in ctx.driver.find_element(
        By.CSS_SELECTOR, "h1.page-title"
    ).text


CASE = {
    "id": "UC-09",
    "feature": "Lịch sử đơn hàng",
    "steps": "Mở lịch sử và chi tiết đơn của user1.",
    "expected": "Hiển thị các đơn thuộc tài khoản đang đăng nhập.",
    "run": run,
}


if __name__ == "__main__":
    from scripts.blackbox_selenium import run_cases

    raise SystemExit(run_cases([CASE]))
