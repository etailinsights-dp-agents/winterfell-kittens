#!/usr/bin/env python3
"""Draws the share image and the two icons from the business name in _config.yml.

Until her logo file arrives, the site's mark is her business name set in the
display typeface. This script draws that mark as pictures:

    assets/img/share.jpg     1200 x 630, shown when a page is shared in a message or post
    assets/img/icon-32.png   the browser tab icon
    assets/img/icon-180.png  the icon on a phone's home screen

A picture cannot read _config.yml, so the name inside these pictures is a copy. To
keep the copy honest, the script also writes _data/brand_images.yml with the name
and place it drew, and the build (_plugins/build_guards.rb) stops when that file
and _config.yml disagree. After changing the name or the place, run this again:

    pip install playwright pyyaml      # and Google Chrome on the machine
    python3 scripts/build_brand_images.py

The pictures are drawn by Chrome from the site's own stylesheet, so they use the
same colors and typefaces as the pages. Run by hand; its output is committed.
"""

from __future__ import annotations

import argparse
import html
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent

RECORD = "_data/brand_images.yml"
RECORD_HEAD = (
    "# Written by scripts/build_brand_images.py: the name and place drawn into the share\n"
    "# image and the icons. The build stops when these differ from _config.yml, so run\n"
    "# the script again after changing either.\n"
)

SHARE_PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<link rel="stylesheet" href="{css}">
<style>
  html, body {{ margin: 0; }}
  body {{ height: 630px; overflow: hidden; width: 1200px; }}
  .share {{
    align-items: center;
    box-sizing: border-box;
    column-gap: 64px;
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto;
    height: 630px;
    padding: 0 88px;
  }}
  .name {{
    color: var(--mist);
    font-family: var(--display);
    font-size: 112px;
    font-weight: 600;
    letter-spacing: -0.01em;
    line-height: 1;
    margin: 0;
  }}
  .name span {{ display: block; white-space: nowrap; width: max-content; }}
  .place {{
    color: var(--lavender);
    font-family: var(--text);
    font-size: 34px;
    font-weight: 500;
    margin: 36px 0 0;
  }}
  .arch {{
    aspect-ratio: 4 / 5;
    border: 2px solid var(--lilac);
    border-radius: 120px 120px 0 0;
    width: 240px;
  }}
</style></head>
<body><div class="hero share">
  <div class="words"><p class="name">{name}</p><p class="place">{place}</p></div>
  <div class="arch"></div>
</div></body></html>
"""

# Shrinks the name two pixels at a time, from 112 px down to 64 px, until every line fits.
FIT_NAME = """() => {
  const name = document.querySelector('.name');
  const room = document.querySelector('.words').clientWidth;
  const widest = () => Math.max(...[...name.querySelectorAll('span')].map(line => line.getBoundingClientRect().width));
  let size = 112;
  while (widest() > room && size > 64) { size -= 2; name.style.fontSize = size + 'px'; }
  return widest() <= room;
}"""

ICON_PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<link rel="stylesheet" href="{css}">
<style>
  html, body {{ margin: 0; }}
  body {{
    align-items: center;
    background: var(--plum);
    color: var(--mist);
    display: flex;
    font-family: var(--display);
    font-size: {font}px;
    font-weight: 600;
    height: {size}px;
    justify-content: center;
    line-height: 1;
    overflow: hidden;
    width: {size}px;
  }}
  span {{ display: block; transform: translateY(-4%); }}
</style></head>
<body><span>{letter}</span></body></html>
"""


def read_business(root: Path) -> dict[str, str]:
    config = yaml.safe_load((root / "_config.yml").read_text(encoding="utf-8"))
    return {"title": str(config["title"]), "location": str(config["location"])}


def name_markup(title: str) -> str:
    """The first word on one line and the rest on the next, as in the phone header."""
    first, _, rest = title.partition(" ")
    lines = [first] + ([rest] if rest else [])
    return "".join(f"<span>{html.escape(line)}</span>" for line in lines)


def draw(root: Path, business: dict[str, str]) -> list[Path]:
    from playwright.sync_api import sync_playwright

    css = (root / "assets" / "css" / "site.css").resolve().as_uri()
    out = root / "assets" / "img"
    out.mkdir(parents=True, exist_ok=True)
    jobs = [
        (
            out / "share.jpg",
            (1200, 630),
            SHARE_PAGE.format(css=css, name=name_markup(business["title"]), place=html.escape(business["location"])),
        ),
        (out / "icon-180.png", (180, 180), ICON_PAGE.format(css=css, size=180, font=150, letter=html.escape(business["title"][:1]))),
        (out / "icon-32.png", (32, 32), ICON_PAGE.format(css=css, size=32, font=28, letter=html.escape(business["title"][:1]))),
    ]

    with tempfile.TemporaryDirectory() as scratch, sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        for target, (width, height), markup in jobs:
            source = Path(scratch) / (target.stem + ".html")
            source.write_text(markup, encoding="utf-8")
            page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
            page.goto(source.as_uri())
            page.evaluate("document.fonts.ready")
            if target.suffix == ".jpg":
                # A longer name is set smaller until its widest line fits beside the arch.
                fits = page.evaluate(FIT_NAME)
                if not fits:
                    raise RuntimeError(f"{target.name}: the name is too long to fit, even at the smallest size")
            missing = page.evaluate("[...document.fonts].filter(f => f.status !== 'loaded').map(f => f.family)")
            # Only the typeface a picture uses has to be loaded; the icons use one of the two.
            used = page.evaluate("getComputedStyle(document.querySelector('.name, span')).fontFamily.split(',')[0].replaceAll('\"', '').trim()")
            if used in missing:
                raise RuntimeError(f"{target.name}: the typeface {used} did not load from {css}")
            if target.suffix == ".jpg":
                page.screenshot(path=str(target), type="jpeg", quality=88)
            else:
                page.screenshot(path=str(target), type="png")
            page.close()
        browser.close()
    return [target for target, _, _ in jobs]


def write_record(root: Path, business: dict[str, str]) -> None:
    body = yaml.safe_dump(business, sort_keys=True, allow_unicode=True, default_flow_style=False)
    (root / RECORD).write_text(RECORD_HEAD + body, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--root", type=Path, default=ROOT, help="the project folder (default: this one)")
    args = parser.parse_args(argv)

    business = read_business(args.root)
    for target in draw(args.root, business):
        print(f"{target.relative_to(args.root)}: {target.stat().st_size:,} bytes")
    write_record(args.root, business)
    print(f"{RECORD}: {business['title']}, {business['location']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
