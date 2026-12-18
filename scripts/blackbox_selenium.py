"""Chạy riêng hoặc toàn bộ kiểm thử hộp đen BOOKSHOP và xuất báo cáo Excel."""
import argparse
import os
import sys
import tempfile
import threading
import traceback
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from werkzeug.serving import make_server

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app import create_app
from app.config import TestingConfig
from app.db import connect, init_db
from app.seed import seed_database
from blackbox_tests import CASES
from blackbox_tests.common import BrowserContext

DEFAULT_REPORT = PROJECT_ROOT / "bao_cao_kiem_thu_hop_den.xlsx"


class BlackBoxConfig(TestingConfig):
    TESTING = False
    WTF_CSRF_ENABLED = True
    SECRET_KEY = "selenium-blackbox-test-key"


def _reset_database(database_path):
    conn = connect(database_path)
    try:
        seed_database(conn, reset=True)
    finally:
        conn.close()


def _create_driver(download_path, headless=True):
    options = webdriver.ChromeOptions()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1440,1000")
    options.add_experimental_option(
        "prefs",
        {
            "download.default_directory": str(download_path),
            "download.prompt_for_download": False,
            "safebrowsing.enabled": True,
        },
    )
    driver_path = os.environ.get("CHROMEDRIVER")
    service = Service(executable_path=driver_path) if driver_path else Service()
    return webdriver.Chrome(service=service, options=options)


def run_cases(cases, output_path=DEFAULT_REPORT, headless=True):
    """Chạy các ca được chọn; các ca còn lại trong Excel được đánh dấu CHƯA CHẠY."""
    results = {}
    temp_dir = tempfile.TemporaryDirectory(prefix="bookshop-blackbox-")
    work_dir = Path(temp_dir.name)
    database_path = str(work_dir / "bookshop.db")
    download_path = work_dir / "downloads"
    download_path.mkdir()
    driver = None
    server = None
    server_thread = None

    try:
        init_db(database_path)
        _reset_database(database_path)
        app = create_app(
            BlackBoxConfig,
            {"DATABASE": database_path, "UPLOAD_FOLDER": str(work_dir / "uploads")},
        )
        server = make_server("127.0.0.1", 0, app, threaded=True)
        base_url = f"http://127.0.0.1:{server.server_port}"
        server_thread = threading.Thread(target=server.serve_forever, daemon=True)
        server_thread.start()
        driver = _create_driver(download_path, headless=headless)
        wait = WebDriverWait(driver, 10)
        driver.get(base_url)
        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "a.brand")))

        ctx = BrowserContext(driver, wait, base_url, download_path)
        for case in cases:
            try:
                _reset_database(database_path)
                driver.delete_all_cookies()
                driver.get(base_url)
                case["run"](ctx)
                results[case["id"]] = {
                    "status": "ĐẠT",
                    "actual": "Hoàn thành đúng kết quả mong đợi.",
                }
                print(f"{case['id']} {case['feature']}: ĐẠT")
            except AssertionError:
                details = traceback.format_exc()
                results[case["id"]] = {
                    "status": "KHÔNG ĐẠT",
                    "actual": details[-6000:],
                }
                print(f"{case['id']} {case['feature']}: KHÔNG ĐẠT\n{details}")
            except Exception:
                details = traceback.format_exc()
                results[case["id"]] = {
                    "status": "LỖI",
                    "actual": details[-6000:],
                }
                print(f"{case['id']} {case['feature']}: LỖI\n{details}")
    except Exception:
        details = traceback.format_exc()
        print(f"Không thể khởi chạy Selenium:\n{details}")
        for case in cases:
            results.setdefault(
                case["id"],
                {"status": "LỖI", "actual": details[-6000:]},
            )
    finally:
        if driver:
            driver.quit()
        if server:
            server.shutdown()
        if server_thread:
            server_thread.join(timeout=5)
        temp_dir.cleanup()

    export_excel(output_path, results)
    print(f"\nĐã xuất báo cáo Excel: {output_path}")
    return 0 if all(results[case["id"]]["status"] == "ĐẠT" for case in cases) else 1


def export_excel(path, results):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Kết quả kiểm thử"
    sheet.append(
        [
            "Mã UC",
            "Chức năng",
            "Bước kiểm thử",
            "Kết quả mong đợi",
            "Kết quả thực tế",
            "Trạng thái",
        ]
    )

    for case in CASES:
        result = results.get(case["id"], {})
        sheet.append(
            [
                case["id"],
                case["feature"],
                case["steps"],
                case["expected"],
                result.get("actual", "Không thuộc phạm vi chạy lần này."),
                result.get("status", "CHƯA CHẠY"),
            ]
        )

    header_fill = PatternFill("solid", fgColor="1F4E78")
    for cell in sheet[1]:
        cell.font = Font(color="FFFFFF", bold=True)
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for row in sheet.iter_rows(min_row=2):
        status = row[-1].value
        row[-1].fill = PatternFill(
            "solid",
            fgColor=(
                "C6EFCE"
                if status == "ĐẠT"
                else "FFC7CE"
                if status in {"KHÔNG ĐẠT", "LỖI"}
                else "FFEB9C"
            ),
        )
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
    for index, width in enumerate([12, 28, 48, 52, 72, 16], start=1):
        sheet.column_dimensions[get_column_letter(index)].width = width
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
    sheet.row_dimensions[1].height = 30

    summary = workbook.create_sheet("Tổng hợp")
    summary.append(["Báo cáo kiểm thử hộp đen BOOKSHOP"])
    summary.append(["Thời gian xuất", datetime.now().strftime("%Y-%m-%d %H:%M:%S")])
    summary.append(["Tổng số Use Case", len(CASES)])
    summary.append(
        ["Đạt", sum(result.get("status") == "ĐẠT" for result in results.values())]
    )
    summary.append(
        [
            "Không đạt / lỗi",
            sum(
                result.get("status") in {"KHÔNG ĐẠT", "LỖI"}
                for result in results.values()
            ),
        ]
    )
    summary.append(
        [
            "Chưa chạy",
            len(CASES) - len(results),
        ]
    )
    summary.column_dimensions["A"].width = 32
    summary.column_dimensions["B"].width = 28
    summary["A1"].font = Font(bold=True, size=14, color="1F4E78")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    workbook.save(path)


def main():
    parser = argparse.ArgumentParser(
        description="Chạy riêng hoặc toàn bộ kiểm thử hộp đen BOOKSHOP."
    )
    parser.add_argument(
        "case_id",
        nargs="?",
        choices=[case["id"] for case in CASES],
        help="Mã UC cần chạy riêng; bỏ trống để chạy toàn bộ.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_REPORT,
        help="Đường dẫn file Excel kết quả.",
    )
    parser.add_argument(
        "--headed",
        "--show-browser",
        action="store_true",
        help="Hiển thị cửa sổ Chrome trong khi chạy kiểm thử.",
    )
    args = parser.parse_args()
    selected = CASES if args.case_id is None else [
        case for case in CASES if case["id"] == args.case_id
    ]
    return run_cases(selected, args.output, headless=not args.headed)


if __name__ == "__main__":
    raise SystemExit(main())
