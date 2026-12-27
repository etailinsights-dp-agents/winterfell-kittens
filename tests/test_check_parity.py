"""scripts/check_parity.py: a rebuilt page against what the Wix page said."""

from __future__ import annotations

import copy
import shutil
from pathlib import Path

import pytest
import yaml

import check_parity
from check_parity import block_types, check_parity as check, compare, load_baseline
from conftest import ROOT, add_page, build, output
from page_facts import read_page
from site_config import load_legacy

LEGACY = load_legacy(ROOT)
VALUES = {"title": "Winterfell Siberian Kittens", "location": "Apex, NC"}

WIX_TEXT = """Kittens raised at home
Our Siberian kittens grow up in a loving family home with five nursery rooms.
Parents are health tested and every kitten leaves with two vaccines."""
WITH_BADGE = WIX_TEXT + "\n5 STAR RATINGS"
BADGE_LEFT_OUT = [{"text": "5 STAR RATINGS", "why": "No source."}]

BASELINE = {
    "path": "/faqs",
    "captured": "2026-12-26",
    "source": "a test",
    "title": "Kittens | Winterfellcats",
    "description": "Siberian kittens\n\nraised at home.",
    "canonical": "https://www.winterfellsiberiankittens.com/faqs",
    "h1": ["Kittens raised at home"],
    "structured_data": [],
    "text": WIX_TEXT,
}

BODY = """<h1>Kittens raised at home</h1>
<p>Our Siberian kittens grow up in a loving family home with five nursery rooms.</p>
<p>Parents are health tested and every kitten leaves with two vaccines.</p>"""


def built(body: str = BODY, title: str = "Kittens | Winterfellcats", description: str = "Siberian kittens raised at home.",
          canonical: str = "https://www.winterfellsiberiankittens.com/faqs", head: str = ""):
    return read_page(
        f'<!DOCTYPE html><html lang="en"><head><title>{title}</title><meta name="description" content="{description}">'
        f'<link rel="canonical" href="{canonical}">{head}</head><body><nav>Menu words</nav><main>{body}</main></body></html>')


def baseline(**changes) -> dict:
    data = copy.deepcopy(BASELINE)
    data.update(changes)
    return data


# One page

def test_a_page_that_kept_everything_passes():
    result = compare(baseline(), built(), VALUES)
    assert result.problems == []
    assert result.lines == ["title: unchanged", "description: unchanged", "canonical: unchanged", "h1: unchanged",
                            "text: 100% of 26 distinct words kept"]


def test_white_space_in_a_title_or_description_is_not_a_difference():
    assert compare(baseline(), built(title="Kittens  |  Winterfellcats"), VALUES).problems == []


@pytest.mark.parametrize("kwargs, message", [
    ({"title": "Siberian kittens for sale"}, "the title changed from 'Kittens | Winterfellcats' to 'Siberian kittens for sale'"),
    ({"description": "New words."}, "the description changed from 'Siberian kittens raised at home.' to 'New words.'"),
    ({"canonical": "https://www.winterfellsiberiankittens.com/kitten"}, "the canonical address is"),
    ({"body": BODY.replace("<h1>Kittens raised at home</h1>", "<h1>Our kittens</h1>")}, "the top heading 'Kittens raised at home' is no longer a heading"),
    ({"body": "<h1>Kittens raised at home</h1><p>Our kittens are lovely.</p>"}, "At least 90% must stay."),
], ids=["title", "description", "canonical", "h1", "text"])
def test_an_unlisted_difference_fails(kwargs, message):
    problems = compare(baseline(), built(**kwargs), VALUES).problems
    assert any(message in problem for problem in problems), problems


def test_the_home_page_canonical_may_gain_its_slash():
    home = baseline(path="/", canonical="https://www.winterfellsiberiankittens.com")
    assert compare(home, built(canonical="https://www.winterfellsiberiankittens.com/"), VALUES).problems == []


def test_a_listed_change_passes_and_is_printed_with_its_reason():
    change = {"what": "title", "now": "Siberian kittens | {title}", "why": "The old title named no breed."}
    result = compare(baseline(changes=[change]), built(title="Siberian kittens | Winterfell Siberian Kittens"), VALUES)
    assert result.problems == []
    assert "title: changed on purpose. The old title named no breed." in result.lines


def test_a_listed_change_that_the_page_does_not_show_fails():
    change = {"what": "title", "now": "Siberian kittens", "why": "Because."}
    problems = compare(baseline(changes=[change]), built(), VALUES).problems
    assert problems == ["the title is 'Kittens | Winterfellcats', but the baseline says it changes to 'Siberian kittens'."]


def test_a_change_may_only_name_values_the_settings_have():
    change = {"what": "title", "now": "{owner}", "why": "Because."}
    problems = compare(baseline(changes=[change]), built(), VALUES).problems
    assert any("names a value that _config.yml does not have: '{owner}'" in problem for problem in problems)


def test_two_top_headings_become_one_and_the_other_stays_a_heading():
    two = baseline(h1=["WinterfellCats Kittens", "1 Year Health Guarantee"],
                   changes=[{"what": "h1", "was": "WinterfellCats Kittens", "now": "{title}", "why": "One name."}])
    body = BODY.replace("<h1>Kittens raised at home</h1>", "<h1>Winterfell Siberian Kittens</h1><h2>1 year health guarantee</h2>")
    result = compare(two, built(body=body + "<p>Kittens raised at home</p>"), VALUES)
    assert result.problems == []
    assert "h1: '1 Year Health Guarantee' is still a heading on the page" in result.lines
    gone = compare(two, built(body=BODY.replace("<h1>Kittens raised at home</h1>", "<h1>Winterfell Siberian Kittens</h1>")), VALUES)
    assert any("'1 Year Health Guarantee' is no longer a heading" in problem for problem in gone.problems)


def test_a_wix_page_with_no_top_heading_accepts_the_new_one_only_as_a_listed_change():
    none = baseline(h1=[], changes=[{"what": "h1", "now": "Kittens raised at home", "why": "The Wix page had no top heading."}])
    assert compare(none, built(), VALUES).problems == []
    assert compare(none, built(body=BODY.replace("<h1>", "<h2>").replace("</h1>", "</h2>")), VALUES).problems != []


def test_a_top_heading_may_be_reworded_or_become_text_when_the_baseline_says_so():
    wix = baseline(h1=["Kittens raised at home", "Reserved Kittens Section", "Discover your companion."],
                   text=WIX_TEXT + "\nReserved Kittens Section\nDiscover your companion.")
    body = BODY + "<p>Discover your companion.</p><h2>Reserved kittens</h2>"
    unlisted = compare(wix, built(body), VALUES)
    assert "the top heading 'Reserved Kittens Section' is no longer a heading on the page" in " ".join(unlisted.problems)

    wix["changes"] = [
        {"what": "heading", "was": "Reserved Kittens Section", "now": "Reserved kittens", "why": "A section heading."},
        {"what": "heading", "was": "Discover your companion.", "now": "Discover your companion.", "as": "text", "why": "A line of text."},
    ]
    listed = compare(wix, built(body), VALUES)
    assert listed.problems == []
    assert "h1: 'Reserved Kittens Section' is now the heading 'Reserved kittens'. A section heading." in listed.lines
    assert "h1: 'Discover your companion.' is now the text 'Discover your companion.'. A line of text." in listed.lines

    gone = compare(wix, built(BODY), VALUES)
    assert gone.problems[:2] == [
        "the baseline says the top heading 'Reserved Kittens Section' becomes 'Reserved kittens', but that is not a heading on the page.",
        "the baseline says the top heading 'Discover your companion.' becomes 'Discover your companion.', but that is not in the page's text."]


def test_business_markup_must_be_carried_over():
    marked = baseline(structured_data=["WebSite", "LocalBusiness"])
    with_one = '<script type="application/ld+json">{"@type": "WebSite", "name": "x"}</script>'
    with_both = with_one + '<script type="application/ld+json">{"@graph": [{"@type": ["LocalBusiness", "PetStore"]}]}</script>'
    assert compare(marked, built(head=with_one), VALUES).problems == ["the page no longer carries this business markup: LocalBusiness."]
    result = compare(marked, built(head=with_both), VALUES)
    assert result.problems == [] and "business markup: LocalBusiness, WebSite kept" in result.lines


def test_block_types_reads_lists_and_graphs():
    assert block_types([{"@type": "WebSite"}, [{"@type": "Article"}], {"@graph": [{"@type": ["A", "B"]}]}, "junk"]) == {"WebSite", "Article", "A", "B"}


def test_words_left_out_on_purpose_are_not_counted_and_the_rest_are_named():
    left_out = baseline(text=WITH_BADGE, not_carried_over=BADGE_LEFT_OUT)
    assert compare(left_out, built(), VALUES).lines[-1] == "text: 100% of 26 distinct words kept"
    result = compare(left_out, built(body=BODY.replace("two vaccines", "2 vaccines")), VALUES)
    assert result.problems == []
    assert result.lines[-1] == "text: 96% of 26 distinct words kept. Not on the new page: two"


def test_words_dropped_without_a_reason_count_and_the_share_is_rounded_down():
    # 26 of 29 words is 89.7%. It must read as 89%, not as the 90% it fails to reach.
    problems = compare(baseline(text=WITH_BADGE), built(), VALUES).problems
    assert problems == ["text: 89% of 29 distinct words kept. Not on the new page: 5, ratings, star. At least 90% must stay."]


def test_a_word_listed_as_left_out_still_counts_if_the_page_kept_it():
    careless = baseline(not_carried_over=[{"text": "vaccines health", "why": "Listed by mistake."}])
    assert compare(careless, built(), VALUES).lines[-1] == "text: 100% of 26 distinct words kept"


def test_curly_and_straight_apostrophes_are_the_same_word():
    wix = baseline(text="It\u2019s the beginning. We\u2019d be honored.", h1=[])
    page = built(body="<h1>x</h1><p>It's the beginning. We'd be honored.</p>")
    assert compare(wix, page, VALUES).lines[-1] == "text: 100% of 6 distinct words kept"


def test_only_the_main_text_counts_so_the_menu_cannot_stand_in_for_lost_words():
    wix = baseline(text="Menu words here", h1=[])
    assert "33% of 3 distinct words kept" in compare(wix, built(body="<h1>x</h1><p>here</p>"), VALUES).problems[-1]


# The baseline files

def write_baseline(folder: Path, name: str, data) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    file = folder / name
    file.write_text(data if isinstance(data, str) else yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")
    return file


@pytest.mark.parametrize("change, message", [
    (lambda data: data.pop("title"), "faqs.yml has no title."),
    (lambda data: data.pop("text"), "faqs.yml has no text."),
    (lambda data: data.update(h1="Kittens"), "h1 must be a list"),
    (lambda data: data.update(changes=[{"what": "text", "now": "x", "why": "y"}]), "each change needs what: title, description, h1 or heading"),
    (lambda data: data.update(changes=[{"what": "title", "now": "x"}]), "the change to title needs both now and why"),
    (lambda data: data.update(not_carried_over=[{"text": "x"}]), "each entry under not_carried_over needs text and why"),
    (lambda data: data.update(changes=[{"what": "heading", "was": "Not a heading there", "now": "x", "why": "y"}]),
     "the heading change names 'Not a heading there', which is not one of the top headings under h1"),
    (lambda data: data.update(changes=[{"what": "heading", "was": "Kittens raised at home", "now": "x", "as": "link", "why": "y"}]),
     "a heading change is as: heading or text. Found 'link'"),
], ids=["no-title", "no-text", "h1-not-a-list", "unknown-change", "change-without-reason", "left-out-without-reason",
        "heading-not-listed", "heading-as-unknown"])
def test_a_baseline_with_a_mistake_is_refused(tmp_path, change, message):
    data = baseline()
    change(data)
    _, problems = load_baseline(write_baseline(tmp_path, "faqs.yml", data))
    assert any(message in problem for problem in problems), problems


def test_a_baseline_that_is_not_yaml_is_refused(tmp_path):
    _, problems = load_baseline(write_baseline(tmp_path, "faqs.yml", "title: [unclosed"))
    assert "faqs.yml is not valid YAML" in problems[0]


# A whole site

@pytest.fixture
def rebuilt(scratch, tmp_path) -> tuple[Path, Path]:
    """A scratch copy where /faqs is rebuilt too, with its baseline: (source, site)."""
    add_page(scratch, "/faqs", body=BODY)
    file = scratch / "pages" / "faqs.md"
    file.write_text(file.read_text().replace("title: Page at /faqs", 'title: "Kittens | Winterfellcats"')
                    .replace("description: What the page at /faqs is about.", "description: Siberian kittens raised at home."))
    write_baseline(scratch / "site-backup" / "baseline", "faqs.yml", baseline())
    process = build(scratch, tmp_path / "site", staging=True)
    assert process.returncode == 0, output(process)
    return scratch, tmp_path / "site"


def test_the_repo_today_passes_with_its_three_rebuilt_pages_compared(preview_site):
    report = check(preview_site, ROOT, LEGACY)
    assert report.all_problems == []
    assert [page.path for page in report.pages] == ["/", "/availablekittens", "/kittens"]
    lines = report.pages[0].lines
    assert lines[:3] == ["title: unchanged", "description: unchanged", "canonical: unchanged"]
    assert any(line.startswith("h1: changed on purpose to 'Winterfell Siberian Kittens'.") for line in lines)
    assert "h1: '1 Year Health Guarantee' is still a heading on the page" in lines
    assert "business markup: LocalBusiness, WebSite kept" in lines
    assert lines[-1] == "text: 99% of 282 distinct words kept. Not on the new page: shares"


def test_available_kittens_keeps_its_title_its_headings_and_its_words(preview_site):
    lines = check(preview_site, ROOT, LEGACY).pages[1].lines
    assert lines[0] == "title: unchanged" and lines[2] == "canonical: unchanged"
    assert lines[1].startswith("description: changed on purpose. A stand-in."), "the Wix description is still to be read"
    assert any(line.startswith("h1: changed on purpose to 'Available kittens'.") for line in lines)
    assert any(line.startswith("h1: 'Reserved Kittens Section' is now the heading 'Reserved kittens'.") for line in lines)
    assert "h1: 'Upcoming Litters' is still a heading on the page" in lines
    assert lines[-1] == "text: 99% of 636 distinct words kept. Not on the new page: after, below, send"


def test_the_kitten_gallery_keeps_every_word_of_its_wix_page(preview_site):
    lines = check(preview_site, ROOT, LEGACY).pages[2].lines
    assert lines[0] == "title: unchanged"
    assert lines[1] == "description: changed on purpose. The Wix page has none, and every page needs its own."
    assert any(line.startswith("h1: changed on purpose to 'Available Siberian Kittens'.") for line in lines)
    assert any(line.startswith("h1: 'Discover your future Winterfell companion.' is now the text") for line in lines)
    assert "h1: 'Kittens List' is still a heading on the page" in lines
    assert lines[-1] == "text: 100% of 59 distinct words kept"


def test_no_baseline_names_a_buyer():
    import check_privacy
    for file in sorted((ROOT / "site-backup" / "baseline").glob("*.yml")):
        assert check_privacy.buyer_lines(file.read_text(encoding="utf-8")) == [], file.name


def test_a_second_rebuilt_page_is_compared_too(rebuilt):
    source, site = rebuilt
    report = check(site, source, LEGACY)
    assert report.all_problems == []
    assert sorted(page.path for page in report.pages) == ["/", "/availablekittens", "/faqs", "/kittens"]


def test_a_page_rebuilt_without_a_baseline_fails(rebuilt):
    source, site = rebuilt
    (source / "site-backup" / "baseline" / "faqs.yml").unlink()
    assert check(site, source, LEGACY).all_problems == [
        "/faqs is built, but site-backup/baseline/ has no baseline for it. Write what the Wix page said before the page is rebuilt."]


def test_a_baseline_may_wait_for_its_page(scratch, preview_site):
    write_baseline(scratch / "site-backup" / "baseline", "faqs.yml", baseline())
    report = check(preview_site, scratch, LEGACY)
    assert report.ok and report.waiting == ["/faqs"]
    assert "A baseline is ready for these pages, which are not built yet: /faqs." in check_parity.markdown(report)


def test_a_baseline_for_an_address_that_is_not_kept_or_a_second_one_fails(scratch, preview_site):
    folder = scratch / "site-backup" / "baseline"
    write_baseline(folder, "old.yml", baseline(path="/sold-litter-a"))
    write_baseline(folder, "home-again.yml", yaml.safe_load((folder / "index.yml").read_text(encoding="utf-8")))
    problems = check(preview_site, scratch, LEGACY).all_problems
    assert "old.yml is the baseline for /sold-litter-a, which is not a kept address in _data/legacy_urls.yml." in problems
    assert any("is a second baseline for /." in problem for problem in problems)


def test_a_change_to_the_live_title_is_caught_on_the_real_home_page(scratch, tmp_path):
    home = scratch / "pages" / "home.html"
    home.write_text(home.read_text(encoding="utf-8").replace('title: "WinterfellCats | Siberian cat breeder"', 'title: "Siberian kittens in Raleigh"'), encoding="utf-8")
    process = build(scratch, tmp_path / "site", staging=True)
    assert process.returncode == 0, output(process)
    problems = check(tmp_path / "site", scratch, LEGACY).all_problems
    assert problems == ["/: the title changed from 'WinterfellCats | Siberian cat breeder' to 'Siberian kittens in Raleigh'. "
                        "Restore it, or list the change in the baseline with the reason."]


def test_the_home_page_follows_a_new_business_name_without_touching_the_baseline(scratch, tmp_path):
    for file in ("_config.yml", "_data/brand_images.yml"):
        path = scratch / file
        path.write_text(path.read_text(encoding="utf-8").replace("title: Winterfell Siberian Kittens", "title: Winterfell Cats"), encoding="utf-8")
    process = build(scratch, tmp_path / "site", staging=True)
    assert process.returncode == 0, output(process)
    report = check(tmp_path / "site", scratch, LEGACY)
    assert report.all_problems == []
    assert any("changed on purpose to 'Winterfell Cats'" in line for line in report.pages[0].lines)


def test_command_line(preview_site, tmp_path, capsys):
    assert check_parity.main(["--site", str(preview_site), "--report", str(tmp_path / "parity.md")]) == 0
    assert (tmp_path / "parity.md").read_text().startswith("## Ranking parity\n\n**Passed.** 3 rebuilt pages compared")
    broken = shutil.copytree(preview_site, tmp_path / "broken")
    home = broken / "index.html"
    home.write_text(home.read_text(encoding="utf-8").replace("<title>WinterfellCats", "<title>Winterfell Cats"), encoding="utf-8")
    assert check_parity.main(["--site", str(broken)]) == 1
    assert "**Failed: 1 problem.**" in capsys.readouterr().out
