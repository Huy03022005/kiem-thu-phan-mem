from urllib.parse import quote

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select


class BrowserContext:
    def __init__(self, driver, wait, base_url, download_path):
        self.driver = driver
        self.wait = wait
        self.base_url = base_url
        self.download_path = download_path

    def go(self, path):
        self.driver.get(f"{self.base_url}{path}")

    def fill(self, name, value):
        field = self.driver.find_element(By.NAME, name)
        field.clear()
        field.send_keys(value)
        return field

    def submit(self, button_text):
        self.driver.find_element(
            By.XPATH, f"//button[normalize-space()='{button_text}']"
        ).click()

    def login(self, username="user1", password="User@1234"):
        self.go("/auth/login")
        self.fill("username", username)
        self.fill("password", password)
        self.submit("Đăng nhập")

    def admin_login(self):
        self.login("admin", "Admin@123")
        self.wait.until(EC.presence_of_element_located((By.ID, "kpi-books")))

    def open_book(self, title):
        self.go(f"/search?keyword={quote(title)}")
        self.wait.until(EC.element_to_be_clickable((By.LINK_TEXT, title))).click()
        self.wait.until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "h1.page-title"))
        )

    def add_book(self, title):
        self.open_book(title)
        self.submit("Thêm vào giỏ hàng")
        self.wait.until(EC.presence_of_element_located((By.ID, "cart-badge")))

    def body_text(self):
        return self.driver.find_element(By.TAG_NAME, "body").text

    def select_value(self, element, value):
        Select(element).select_by_value(value)
