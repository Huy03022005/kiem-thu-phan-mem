from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from blackbox_tests.common import BrowserContext


def run(ctx: BrowserContext):
    ctx.login()
    ctx.add_book("Mắt biếc")
    ctx.go("/cart")
    ctx.driver.find_element(By.LINK_TEXT, "Đặt hàng").click()
    ctx.wait.until(EC.presence_of_element_located((By.ID, "f-receiver_name")))
    ctx.fill("receiver_name", "Người nhận Selenium")
    ctx.fill("phone", "0912345678")
    ctx.fill("address", "123 Đường Kiểm Thử, Hà Nội")
    ctx.submit("Xác nhận đặt hàng")
    ctx.wait.until(EC.url_matches(r".*/order/\d+$"))
    body = ctx.body_text()
    assert "Người nhận Selenium" in body
    assert "Đặt hàng thành công" in body


CASE = {
    "id": "UC-08",
    "feature": "Đặt hàng",
    "steps": "Đăng nhập, thêm sách và xác nhận thông tin giao hàng.",
    "expected": "Đơn hàng được tạo và trang chi tiết đơn được mở.",
    "run": run,
}


if __name__ == "__main__":
    from scripts.blackbox_selenium import run_cases

    raise SystemExit(run_cases([CASE]))
