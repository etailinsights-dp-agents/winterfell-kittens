"""scripts/check_layout.py: what a visitor meets at each window width.

These tests open pages in Chrome. Each rule is first shown to fire on a small
page that breaks it, so a pass on the real site means something.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import check_layout
from check_layout import AXE_FILE, Finding, LayoutReport, check_layout as check, judge, pages_in
from conftest import ROOT

BASE = "/winterfell-kittens"
AXE = ROOT / AXE_FILE

PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>{title}</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>body {{ margin: 0; font: 18px/1.5 sans-serif; color: #111; background: #fff; }}</style></head>
<body>{header}<main><h1>{title}</h1>{body}</main></body></html>"""

PAGES = {
    "sound": '<p>Plenty of room. Read <a href="#x">this link in a sentence</a>, which is exempt.</p>'
             '<p><a href="#x" style="display:inline-block;padding:12px 20px">A link that stands alone</a></p>'
             '<p style="--label:1;font-size:14px">A label at 14 px</p>'
             '<p hidden style="font-size:8px">Hidden words</p>'
             '<span style="position:absolute;width:1px;height:1px;overflow:hidden;font-size:8px">For screen readers</span>',
    "folded": '<details><summary style="display:block;min-height:44px">More</summary>'
              '<p style="font-size:8px">Tiny words behind a fold</p><div style="width:700px">A wide box behind a fold</div></details>',
    "wide": '<div style="width:900px">A box 900 px wide</div>',
    "tiny": '<p style="font-size:12px">Twelve pixel words</p>',
    "small-unmarked": '<p style="font-size:15px">Fifteen pixels and no mark</p>',
    "small-label": '<p style="--label:1;font-size:13px">A label at thirteen</p>',
    "targets": '<button style="width:30px;height:30px;padding:0;border:0">x</button>'
               '<p><a href="#x" style="display:inline-block">Go</a></p>',
    "unreadable": '<p style="color:#bbb">Pale grey words on white</p><img src="data:image/gif;base64,R0lGODlhAQABAAAAACwAAAAAAQABAAA=">',
}


@pytest.fixture(scope="module")
def measured(tmp_path_factory) -> LayoutReport:
    """Every test page, opened once at a phone width and once at a desktop width."""
    site = tmp_path_factory.mktemp("layout")
    for name, body in PAGES.items():
        header = '<header style="height:80px">The site name</header>' if name == "wide" else '<header style="height:64px">The site name</header>'
        (site / f"{name}.html").write_text(PAGE.format(title=name.capitalize(), body=body, header=header), encoding="utf-8")
    (site / "old.html").write_text('<!DOCTYPE html><html><head><meta http-equiv="refresh" content="0; url=sound"></head></html>', encoding="utf-8")
    return check(site, "", widths=[360, 1280], axe_file=AXE, axe_widths=[360])


def found(report: LayoutReport, *key) -> list[Finding]:
    return [finding for finding in report.findings if finding.key[: len(key)] == key]


def test_every_page_but_the_stub_was_measured(measured):
    assert measured.errors == []
    # Eight pages at two widths, and the page with a fold once more at each width with the fold open.
    assert (measured.pages, measured.views, measured.axe_runs) == (8, 18, 9)


def test_what_a_page_keeps_folded_away_is_measured_once_it_is_unfolded(measured):
    folded = [finding for finding in measured.findings if finding.where.startswith("/folded ")]
    assert {finding.where for finding in folded} == {"/folded at 360 px, everything unfolded", "/folded at 1280 px, everything unfolded"}, \
        "closed, the page is sound"
    messages = {finding.message for finding in folded}
    assert "Small text: 8 px in p ('Tiny words behind a fold'). Only a label may be under 16 px." in messages
    assert "Sideways scroll: /folded is 700 px wide in a 360 px window." in messages


def test_a_sound_page_has_no_findings(measured):
    assert [finding for finding in measured.findings if finding.where.startswith("/sound ")] == []


def test_a_page_wider_than_the_window_is_caught_only_where_it_overflows(measured):
    assert [(finding.where, finding.message) for finding in found(measured, "scroll") if finding.where.startswith("/wide ")] == [
        ("/wide at 360 px", "Sideways scroll: /wide is 900 px wide in a 360 px window.")]


def test_a_header_over_64_px_is_caught_on_a_phone_only(measured):
    assert [(finding.where, finding.message) for finding in found(measured, "header")] == [
        ("/wide at 360 px", "Tall header: the header is 80 px tall on a phone. It may take 64 px at most.")]


def test_text_under_14_px_is_caught_even_in_a_label(measured):
    tiny = [finding for finding in found(measured, "text", "p", False) if "Twelve" in finding.message]
    assert tiny[0].message == "Small text: 12 px in p ('Twelve pixel words'). Only a label may be under 16 px."
    labels = found(measured, "text", "p", True)
    assert {finding.where for finding in labels} == {"/small-label at 360 px", "/small-label at 1280 px"}
    assert labels[0].message == "Small text: 13 px in p ('A label at thirteen'). A label may not go under 14 px."


def test_text_under_16_px_needs_the_label_mark(measured):
    wheres = {finding.where for finding in found(measured, "text") if "Fifteen" in finding.message}
    assert wheres == {"/small-unmarked at 360 px", "/small-unmarked at 1280 px"}


def test_small_tap_targets_are_caught(measured):
    button = found(measured, "target", "button")
    assert button[0].message == "Small tap target: button ('x') is 30 by 30 px. It needs 44 by 44."
    link = found(measured, "target", "a")
    assert link and "('Go')" in link[0].message, "a link that stands alone is a tap target"
    assert all(finding.where.startswith("/targets ") for finding in button + link)


def test_axe_reads_the_page_at_the_chosen_widths(measured):
    rules = {finding.key[1] for finding in found(measured, "axe")}
    assert {"color-contrast", "image-alt"} <= rules
    assert {finding.where for finding in found(measured, "axe")} == {"/unreadable at 360 px"}


def test_the_report_groups_a_finding_seen_in_several_views(measured):
    lines = measured.problems
    fifteen = [line for line in lines if "Fifteen" in line]
    assert fifteen == ["Small text: 15 px in p ('Fifteen pixels and no mark'). Only a label may be under 16 px. "
                       "Seen in 2 views: /small-unmarked at 360 px; /small-unmarked at 1280 px."]
    assert not measured.ok
    text = check_layout.markdown(measured, [360, 1280])
    assert text.startswith("## Layout and accessibility check\n\n**Failed: ")
    assert "8 pages at 2 widths (360, 1280 px): 18 views measured for sideways scroll, text size, tap targets and header height" in text


# Pure parts

def test_pages_in_lists_addresses_and_leaves_stubs_out(tmp_path):
    for name in ("index.html", "kittens.html", "adoptionapplication/waitlist.html", "spike/folder/index.html"):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text("<title>x</title>", encoding="utf-8")
    (tmp_path / "old.html").write_text('<meta http-equiv="refresh" content="0; url=/kittens">', encoding="utf-8")
    assert pages_in(tmp_path) == ["/adoptionapplication/waitlist", "/", "/kittens", "/spike/folder/"]


def test_judge_reports_each_thing_once_per_view():
    twice = {"pageWidth": 360, "windowWidth": 360, "headerHeight": 64, "targets": [],
             "small": [{"words": "a", "size": 12, "where": "p.note", "label": False}, {"words": "a", "size": 12, "where": "p.note", "label": False},
                       {"words": "b", "size": 12, "where": "p.note", "label": False}]}
    assert [finding.key[-1] for finding in judge(twice, "/x", "/x at 360 px")] == ["a", "b"]


def test_the_worst_sighting_is_the_one_reported():
    report = LayoutReport(findings=[
        Finding(("scroll", "/x"), "/x at 390 px", "Sideways scroll: /x is 400 px wide in a 390 px window.", size=10),
        Finding(("scroll", "/x"), "/x at 360 px", "Sideways scroll: /x is 400 px wide in a 360 px window.", size=40),
    ])
    assert report.problems == ["Sideways scroll: /x is 400 px wide in a 360 px window. Seen in 2 views: /x at 390 px; /x at 360 px."]


def test_a_missing_site_or_a_missing_axe_file_is_an_error_not_a_pass(tmp_path):
    assert "is not a folder" in check(tmp_path / "nowhere", "").errors[0]
    (tmp_path / "index.html").write_text(PAGE.format(title="Home", body="", header=""), encoding="utf-8")
    report = check(tmp_path, "", axe_file=tmp_path / "axe.min.js")
    assert not report.ok and 'Run "npm ci" first' in report.errors[0]


# The real site

def test_the_home_page_and_the_shared_parts_pass_with_the_menu_opened(preview_site):
    report = check(preview_site, BASE, pages=["/", "/preview-parts", "/kittens"], widths=[390, 1280], axe_file=AXE)
    assert report.problems == []
    # Home at 390: as loaded, menu open, then each of the three groups. At 1280: as loaded, then each group.
    assert report.views == (1 + 1 + 3) + (1 + 3) + 2 + 2
    assert report.axe_runs == report.views


def test_available_kittens_passes_closed_and_with_every_earlier_litter_open(preview_site):
    report = check(preview_site, BASE, pages=["/availablekittens"], widths=[360, 390, 1280], axe_file=AXE)
    assert report.problems == []
    assert report.views == 3 * 2, "at each width as loaded, then with everything unfolded"
    assert report.axe_runs == 2 * 2


def test_command_line(preview_site, tmp_path, capsys):
    status = check_layout.main(["--site", str(preview_site), "--staging", "--page", "/", "--width", "360", "--no-axe",
                                "--report", str(tmp_path / "layout.md")])
    assert status == 0
    assert "**Passed.** 1 pages at 1 widths (360 px): 5 views measured" in (tmp_path / "layout.md").read_text()
