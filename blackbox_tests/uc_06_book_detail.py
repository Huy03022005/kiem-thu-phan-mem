from blackbox_tests.common import BrowserContext


def run(ctx: BrowserContext):
    ctx.open_book("Mắt biếc")
    body = ctx.body_text()
    assert "Mắt biếc" in body
    assert "Nguyễn Nhật Ánh" in body
    assert "Giới thiệu" in body


CASE = {
    "id": "UC-06",
    "feature": "Chi tiết sách",
    "steps": "Mở chi tiết một sách từ kết quả tìm kiếm.",
    "expected": "Tên sách, tác giả và mô tả được hiển thị.",
    "run": run,
}


if __name__ == "__main__":
    from scripts.blackbox_selenium import run_cases

    raise SystemExit(run_cases([CASE]))
