from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from blackbox_tests.common import BrowserContext


def run(ctx: BrowserContext):
    assert "Tìm cuốn sách tiếp theo" in ctx.body_text()
    ctx.driver.find_element(
        By.CSS_SELECTOR, ".chips a[href^='/category/']"
    ).click()
    ctx.wait.until(
        EC.presence_of_element_located(
            (By.XPATH, "//h1[normalize-space()='Văn học Việt Nam']")
        )
    )
    assert "Tôi thấy hoa vàng trên cỏ xanh" in ctx.body_text()


CASE = {
    "id": "UC-04",
    "feature": "Duyệt sách và danh mục",
    "steps": "Mở trang chủ, chọn danh mục Văn học Việt Nam.",
    "expected": "Danh mục và các sách thuộc danh mục được hiển thị.",
    "run": run,
}


if __name__ == "__main__":
    from scripts.blackbox_selenium import run_cases

    raise SystemExit(run_cases([CASE]))
