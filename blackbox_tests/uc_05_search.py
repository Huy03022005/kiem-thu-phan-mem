from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from blackbox_tests.common import BrowserContext


def run(ctx: BrowserContext):
    search = ctx.driver.find_element(
        By.CSS_SELECTOR, ".hero-search input[name='keyword']"
    )
    search.send_keys("Mắt biếc")
    ctx.driver.find_element(
        By.CSS_SELECTOR, ".hero-search button[type='submit']"
    ).click()
    ctx.wait.until(
        EC.presence_of_element_located(
            (By.XPATH, "//*[contains(text(), 'Kết quả cho')]")
        )
    )
    assert "Mắt biếc" in ctx.body_text()


CASE = {
    "id": "UC-05",
    "feature": "Tìm kiếm sách",
    "steps": "Tìm theo tên sách có dấu.",
    "expected": "Kết quả phù hợp được hiển thị.",
    "run": run,
}


if __name__ == "__main__":
    from scripts.blackbox_selenium import run_cases

    raise SystemExit(run_cases([CASE]))
