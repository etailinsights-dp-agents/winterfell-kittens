"""assets/js/site.js on the kitten pages: a kitten's age, and a long list shown a step at a time.

These tests open the built pages in Chrome with the clock set, so they show what a
visitor sees. Each behavior is also shown with scripts turned off, where the page
must still say everything.
"""

from __future__ import annotations

import datetime
from pathlib import Path

import pytest
import yaml
from playwright.sync_api import sync_playwright

from conftest import ROOT, build, copy_source, edit_yaml, output
from ghpages_emulator import serve

BASE = "/winterfell-kittens"
TODAY = datetime.datetime(2026, 12, 26, 15, 0)
SCRIPT = ROOT / "assets" / "js" / "site.js"


@pytest.fixture(scope="module")
def chrome():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        yield browser
        browser.close()


def open_page(chrome, url: str, scripts: bool = True, today: datetime.datetime = TODAY):
    context = chrome.new_context(java_script_enabled=scripts, viewport={"width": 390, "height": 844})
    context.set_default_timeout(10_000)
    page = context.new_page()
    if scripts:
        # Only the date is set. Timers keep running, so the page behaves as it does for a visitor.
        page.clock.set_fixed_time(today)
    page.goto(url, wait_until="load")
    return page


@pytest.fixture(scope="module")
def every_kitten(tmp_path_factory) -> Path:
    """The preview with the earlier listings moved to the gallery, so that the gallery holds all 115 kittens."""
    work = tmp_path_factory.mktemp("gallery")
    source = copy_source(work / "source")
    edit_yaml(source / "_data" / "site.yml", lambda facts: facts.update(earlier_listings="gallery"))
    process = build(source, work / "site", staging=True)
    assert process.returncode == 0, output(process)
    return work / "site"


# A kitten's age

def test_a_kitten_still_here_shows_its_age_today(preview_site, chrome):
    with serve(preview_site, BASE) as base:
        page = open_page(chrome, base + "/availablekittens")
        assert page.locator("#orion-born-2026-07-07 .card__facts li").nth(1).inner_text() == "Born July 7, 2026, 5 months old"
        assert page.locator("#nissa-nissa-n-2 .card__facts li").nth(2).inner_text() == "Born October 30, 2026, 8 weeks old"
        assert page.locator("[data-born]").count() == 17, "only the kittens that are still here"
        later = open_page(chrome, base + "/availablekittens", today=datetime.datetime(2027, 1, 9, 9, 0))
        assert later.locator("#nissa-nissa-n-2 [data-born]").inner_text() == ", 10 weeks old", "the age is counted on the day of the visit"


def test_without_scripts_the_birth_date_still_stands(preview_site, chrome):
    with serve(preview_site, BASE) as base:
        page = open_page(chrome, base + "/availablekittens", scripts=False)
        assert page.locator("#orion-born-2026-07-07 .card__facts li").nth(1).inner_text() == "Born July 7, 2026"


@pytest.mark.parametrize("born, age", [
    ("2026-12-27", ""), ("2026-12-26", ""), ("2026-12-25", ", 1 day old"), ("2026-12-20", ", 6 days old"),
    ("2026-12-19", ", 1 week old"), ("2026-12-05", ", 3 weeks old"), ("2026-09-06", ", 15 weeks old"),
    ("2026-09-05", ", 3 months old"), ("2026-07-07", ", 5 months old"), ("2026-06-27", ", 5 months old"),
    ("2026-06-26", ", 6 months old"), ("2025-12-27", ", 11 months old"), ("2025-01-22", ", 23 months old"),
    ("2024-12-26", ", 2 years old"), ("not a date", ""),
])
def test_ages_are_given_in_days_then_weeks_then_months(tmp_path, chrome, born, age):
    page_file = tmp_path / "age.html"
    page_file.write_text(f'<!DOCTYPE html><html lang="en"><title>Age</title><p>Born<span data-born="{born}"></span></p>'
                         f'<script src="{SCRIPT.as_uri()}"></script></html>', encoding="utf-8")
    page = open_page(chrome, page_file.as_uri())
    assert page.locator("[data-born]").inner_text() == age


# A long list, a step at a time

def shown_kittens(page) -> int:
    return page.locator("[data-group]:not([hidden]) article.card").count()


def test_the_gallery_today_is_short_enough_to_show_whole(preview_site, chrome):
    with serve(preview_site, BASE) as base:
        page = open_page(chrome, base + "/kittens")
        assert page.locator("[data-group][hidden]").count() == 0 and shown_kittens(page) == 17
        assert not page.locator("[data-show-more-button]").is_visible()


def test_a_gallery_of_every_kitten_opens_with_the_newest_litters_and_grows_on_request(every_kitten, chrome):
    with serve(every_kitten, BASE) as base:
        page = open_page(chrome, base + "/kittens")
        groups = page.locator("[data-group]")
        assert groups.count() == 31
        # Litters are shown whole: 3 + 1 + 3 + 4 + 6 + 4 + 4 kittens is the first step past 24.
        assert page.locator("[data-group]:not([hidden])").count() == 7 and shown_kittens(page) == 25
        more = page.locator("[data-show-more-button]")
        assert more.is_visible() and more.inner_text() == "Show more kittens"

        more.click()
        # The next litters hold 1 + 1 + 4 + 2 + 1 + 5 + 6 + 3 kittens, and the litter with a note alone counts as one.
        assert page.locator("[data-group]:not([hidden])").count() == 16 and shown_kittens(page) == 25 + 23
        assert page.evaluate("document.activeElement.textContent") == "Born July 7, 2026", "the keyboard lands on the first new litter"

        clicks = 1
        while more.is_visible():
            more.click()
            clicks += 1
        assert clicks == 4 and shown_kittens(page) == 115, "25, then 23, 26, 27 and the last 14"
        assert page.locator("[data-group][hidden]").count() == 0


def test_a_link_to_a_kitten_further_down_opens_the_list_as_far_as_that_kitten(every_kitten, chrome):
    with serve(every_kitten, BASE) as base:
        page = open_page(chrome, base + "/kittens#silverwing-s")
        assert page.locator("#silverwing-s").is_visible()
        assert page.locator("#litter-s").get_attribute("hidden") is None
        assert page.locator("#litter-r").get_attribute("hidden") is not None, "the litters after it stay folded away"
        assert page.locator("[data-show-more-button]").is_visible()
        assert page.evaluate("document.querySelector('#silverwing-s').getBoundingClientRect().top") < 844, "and it is scrolled into view"


def test_without_scripts_the_whole_list_is_shown(every_kitten, chrome):
    with serve(every_kitten, BASE) as base:
        page = open_page(chrome, base + "/kittens", scripts=False)
        assert page.locator("[data-group][hidden]").count() == 0 and shown_kittens(page) == 115
        assert not page.locator("[data-show-more-button]").is_visible()
        names = yaml.safe_load((ROOT / "_data" / "kittens.yml").read_text(encoding="utf-8"))
        assert page.locator("article.card h4").count() == len(names)


def test_the_script_stays_small():
    assert SCRIPT.stat().st_size < 8_000, "the whole site may use 50 KB of JavaScript"


def test_a_button_that_only_works_with_scripts_is_not_shown_without_them(preview_site, chrome):
    with serve(preview_site, BASE) as base:
        plain = open_page(chrome, base + "/preview-parts", scripts=False)
        assert plain.locator("[data-gallery-move]").count() == 2
        assert not plain.locator("[data-gallery-move]").first.is_visible(), "the hidden attribute wins over the button's own display"
        scripted = open_page(chrome, base + "/preview-parts")
        assert scripted.locator("[data-gallery-move]").first.is_visible()
