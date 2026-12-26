"""The local web server, the brand pictures and the font files."""

from __future__ import annotations

import gzip
import urllib.request
from pathlib import Path

import pytest
import yaml

import build_brand_images
import build_fonts
from conftest import ROOT
from ghpages_emulator import serve
from page_facts import words_in

BASE = "/winterfell-kittens"


def get(url: str, **headers) -> tuple[int, dict, bytes]:
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=10) as answer:
        return answer.status, dict(answer.headers), answer.read()


# The local web server

def test_files_are_sent_with_the_type_a_browser_needs(preview_site):
    with serve(preview_site, BASE) as base:
        for path, kind in [("/", "text/html; charset=utf-8"), ("/assets/css/site.css", "text/css; charset=utf-8"),
                           ("/assets/js/site.js", "text/javascript; charset=utf-8"), ("/assets/fonts/jost-400-600.woff2", "font/woff2"),
                           ("/assets/img/share.jpg", "image/jpeg"), ("/assets/img/icon-32.png", "image/png")]:
            status, headers, _ = get(base + path)
            assert (status, headers["Content-Type"]) == (200, kind), path


def test_text_is_gzipped_only_for_a_browser_that_accepts_it(preview_site):
    with serve(preview_site, BASE) as base:
        _, plain_headers, plain = get(base + "/assets/css/site.css")
        _, headers, packed = get(base + "/assets/css/site.css", **{"Accept-Encoding": "gzip"})
        _, font_headers, font = get(base + "/assets/fonts/jost-400-600.woff2", **{"Accept-Encoding": "gzip"})
    assert "Content-Encoding" not in plain_headers
    assert headers["Content-Encoding"] == "gzip" and len(packed) < len(plain) and gzip.decompress(packed) == plain
    assert "Content-Encoding" not in font_headers and font == (preview_site / "assets" / "fonts" / "jost-400-600.woff2").read_bytes()


# The brand pictures

def test_the_pictures_were_drawn_from_the_name_and_place_in_the_settings():
    drawn = yaml.safe_load((ROOT / build_brand_images.RECORD).read_text(encoding="utf-8"))
    assert drawn == build_brand_images.read_business(ROOT)
    for name in ("share.jpg", "icon-32.png", "icon-180.png"):
        assert (ROOT / "assets" / "img" / name).stat().st_size > 500, name


def test_the_name_is_set_on_two_lines_and_escaped():
    assert build_brand_images.name_markup("Winterfell Siberian Kittens") == "<span>Winterfell</span><span>Siberian Kittens</span>"
    assert build_brand_images.name_markup("Winterfell") == "<span>Winterfell</span>"
    assert build_brand_images.name_markup("Cats & <Kittens>") == "<span>Cats</span><span>&amp; &lt;Kittens&gt;</span>"


def test_the_record_is_rewritten_from_the_settings(tmp_path):
    (tmp_path / "_data").mkdir()
    build_brand_images.write_record(tmp_path, {"title": "A & B", "location": "Apex, NC"})
    text = (tmp_path / "_data" / "brand_images.yml").read_text(encoding="utf-8")
    assert text.startswith("# Written by scripts/build_brand_images.py")
    assert yaml.safe_load(text) == {"title": "A & B", "location": "Apex, NC"}


def test_the_share_picture_has_the_size_the_page_announces():
    data = (ROOT / "assets" / "img" / "share.jpg").read_bytes()
    assert data[:3] == b"\xff\xd8\xff"
    # The first start-of-frame marker holds the height and the width.
    index = next(i for i in range(len(data) - 9) if data[i] == 0xFF and data[i + 1] in (0xC0, 0xC2))
    height, width = int.from_bytes(data[index + 5:index + 7], "big"), int.from_bytes(data[index + 7:index + 9], "big")
    assert (width, height) == (1200, 630)
    head = (ROOT / "_includes" / "head.html").read_text(encoding="utf-8")
    assert '<meta property="og:image:width" content="1200">' in head and '<meta property="og:image:height" content="630">' in head


@pytest.mark.parametrize("name, size", [("icon-32.png", 32), ("icon-180.png", 180)])
def test_the_icons_are_square_png_files_of_the_named_size(name, size):
    data = (ROOT / "assets" / "img" / name).read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    assert (int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")) == (size, size)


# The fonts

def test_every_font_the_script_makes_is_in_the_repo_with_its_license():
    css = (ROOT / "assets" / "css" / "site.css").read_text(encoding="utf-8")
    for font in build_fonts.FONTS:
        file = ROOT / "assets" / "fonts" / font["out"]
        assert file.read_bytes()[:4] == b"wOF2", font["out"]
        assert file.stat().st_size < 30_000, "a subset font should stay small"
        assert f"../fonts/{font['out']}" in css
        assert "SIL OPEN FONT LICENSE" in (ROOT / "assets" / "fonts" / font["license_out"]).read_text(encoding="utf-8")
    assert sorted(path.name for path in (ROOT / "assets" / "fonts").glob("*.woff2")) == sorted(font["out"] for font in build_fonts.FONTS)


def test_the_font_script_says_what_is_missing(tmp_path, capsys):
    assert build_fonts.main([str(tmp_path)]) == 2
    assert "jost/Jost[wght].ttf" in capsys.readouterr().err


# Words

def test_an_apostrophe_is_the_same_word_however_it_is_typed():
    assert words_in("It\u2019s Parents\u2019 day") == words_in("It's Parents' day") == ["it's", "parents", "day"]
