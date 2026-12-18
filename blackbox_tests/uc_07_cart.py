from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from blackbox_tests.common import BrowserContext


def run(ctx: BrowserContext):
    ctx.add_book("Mắt biếc")
    ctx.go("/cart")
    quantity = ctx.driver.find_element(
        By.CSS_SELECTOR, "form[action='/cart/update'] input[name='quantity']"
    )
    quantity.clear()
    quantity.send_keys("2")
    ctx.driver.find_element(
        By.XPATH, "//button[normalize-space()='Cập nhật']"
    ).click()
    ctx.wait.until(
        EC.text_to_be_present_in_element(
            (By.CLASS_NAME, "cart-summary"), "2 cuốn"
        )
    )
    ctx.driver.find_element(By.XPATH, "//button[normalize-space()='Xóa']").click()
    ctx.wait.until(
        EC.text_to_be_present_in_element(
            (By.CLASS_NAME, "empty-state"), "Giỏ hàng đang trống"
        )
    )


CASE = {
    "id": "UC-07",
    "feature": "Giỏ hàng",
    "steps": "Thêm sách, đổi số lượng và xóa sách khỏi giỏ.",
    "expected": "Giỏ hàng cập nhật đúng số lượng và trạng thái rỗng sau khi xóa.",
    "run": run,
}


if __name__ == "__main__":
    from scripts.blackbox_selenium import run_cases

    raise SystemExit(run_cases([CASE]))
