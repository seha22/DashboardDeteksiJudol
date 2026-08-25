import pytest
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from utils.sanitize import sanitize_input


def test_strips_html_tags():
    assert sanitize_input("<b>hello</b>") == "hello"


def test_strips_script_tag():
    assert "<script>" not in sanitize_input("<script>alert(1)</script>text")


def test_removes_null_bytes():
    assert "\x00" not in sanitize_input("hello\x00world")


def test_trims_whitespace():
    assert sanitize_input("  hello  ") == "hello"


def test_non_string_returns_empty():
    assert sanitize_input(None) == ""  # type: ignore


def test_preserves_normal_text():
    text = "Cuaca Jakarta hari ini cerah berawan."
    assert sanitize_input(text) == text
