"""Test cho các hàm tiện ích (utils/helpers.py): mỗi hàm là một đơn vị nhỏ, dễ phủ nhánh."""
import io
import os

import pytest
from werkzeug.datastructures import FileStorage

from app.exceptions import ValidationError
from app.utils.helpers import allowed_image, format_vnd, normalize_text, parse_int, save_cover_image, to_search_key


@pytest.mark.parametrize("value, expected", [(None, ""), ("  abc  ", "abc"), (123, "123"), ("", "")])
def test_normalize_text(value, expected):
    assert normalize_text(value) == expected


@pytest.mark.parametrize("value, default, expected", [("12", None, 12), (" 7 ", None, 7), ("-3", None, -3), ("abc", None, None), ("1.5", 0, 0), (None, 9, 9), ("", 5, 5), (True, 1, 1), (4, None, 4)])
def test_parse_int(value, default, expected):
    assert parse_int(value, default) == expected


@pytest.mark.parametrize("amount, expected", [(0, "0 ₫"), (999, "999 ₫"), (1000, "1.000 ₫"), (1234567, "1.234.567 ₫"), ("85000", "85.000 ₫"), (None, "0 ₫"), ("x", "0 ₫")])
def test_format_vnd(amount, expected):
    assert format_vnd(amount) == expected


def test_to_search_key_normalizes_unicode_forms():
    import unicodedata

    assert to_search_key("ĐẮC") == to_search_key(unicodedata.normalize("NFD", "đắc")) == "đắc"


@pytest.mark.parametrize("name, expected", [("a.png", True), ("A.JPG", True), ("x.webp", True), ("x.exe", False), ("noext", False), ("", False), (None, False), ("a.png.php", False)])
def test_allowed_image(name, expected):
    assert allowed_image(name) is expected


def test_save_cover_image_saves_with_random_safe_name(tmp_path):
    upload = FileStorage(io.BytesIO(b"data"), filename="../../Ảnh bìa.PNG")
    name = save_cover_image(upload, str(tmp_path / "up"))
    assert name.endswith(".png") and ".." not in name and "/" not in name
    assert os.path.exists(tmp_path / "up" / name)


@pytest.mark.parametrize("upload", [None, FileStorage(io.BytesIO(b""), filename="")])
def test_save_cover_image_without_file_returns_none(tmp_path, upload):
    assert save_cover_image(upload, str(tmp_path)) is None


def test_save_cover_image_rejects_bad_extension(tmp_path):
    with pytest.raises(ValidationError):
        save_cover_image(FileStorage(io.BytesIO(b"x"), filename="shell.php"), str(tmp_path))
    assert os.listdir(tmp_path) == []
