"""scripts/check_html.py: the markup rules for every page of a built site."""

from __future__ import annotations

from pathlib import Path

import pytest

import check_html
from check_html import check_html as check
from check_html import page_problems, verification_tags
from conftest import ROOT, kittens_here
from page_facts import read_page

TAGS = {"google-site-verification": "abc"}
OWNED = '<meta name="google-site-verification" content="abc">'


def html(body: str, title: str = "A page", head: str = "", lang: str = ' lang="en"') -> str:
    return f"<!DOCTYPE html><html{lang}><head><title>{title}</title>{head}</head><body><main>{body}</main></body></html>"


def kept(address: str, description: str | None = "What this page is about.") -> str:
    """The head of a page that search engines may index."""
    tags = f'<link rel="canonical" href="https://www.example.com{address}">' + OWNED
    return tags + (f'<meta name="description" content="{description}">' if description else "")


def write(site: Path, files: dict[str, str]) -> Path:
    for name, text in files.items():
        (site / name).parent.mkdir(parents=True, exist_ok=True)
        (site / name).write_text(text, encoding="utf-8")
    return site


def problems_of(body: str, **kwargs) -> list[str]:
    return page_problems(read_page(html(body, **kwargs)))


# One page

def test_a_sound_page_has_no_problems():
    assert problems_of('<h1>Kittens</h1><h2>Litter A</h2><h3>Arya</h3><h2>Litter B</h2><img src="a.jpg" alt="Arya at 8 weeks">') == []


@pytest.mark.parametrize("body, kwargs, message", [
    ("<h1>One</h1>", {"lang": ""}, "does not name its language"),
    ("<h1>One</h1>", {"title": " "}, "the page has no title"),
    ("<p>No heading</p>", {}, "exactly one top heading (h1). This one has 0: none."),
    ("<h1>One</h1><h1>Two</h1>", {}, "This one has 2: 'One', 'Two'."),
    ("<h1>One</h1><h3>Deep</h3>", {}, "the h3 'Deep' follows an h1, which skips a heading level."),
    ("<h2>Early</h2><h1>One</h1>", {}, "the h2 'Early' follows the start of the page"),
    ('<h1>One</h1><img src="/img/a.jpg">', {}, "a.jpg has no alt attribute"),
    ('<h1>One</h1><img src="/img/a.jpg" alt="IMG_4355_edited.jpg">', {}, "which is a file name"),
    ('<h1>One</h1><img src="/img/a.jpg" alt="ChatGPT Image May 17, 2026.png">', {}, "which is a file name"),
    ('<h1>One</h1><img src="/img/a.jpg" alt="DSC_0042">', {}, "which is a file name"),
], ids=["no-lang", "no-title", "no-h1", "two-h1", "skipped-level", "h2-first", "no-alt", "file-name-alt", "file-name-with-spaces", "camera-number"])
def test_page_problems(body, kwargs, message):
    found = problems_of(body, **kwargs)
    assert any(message in problem for problem in found), found


def test_decorative_and_described_images_pass():
    assert problems_of('<h1>One</h1><img src="a.jpg" alt=""><img src="b.jpg" alt="Queen Sansa, a blue lynx point Siberian">') == []
    assert problems_of('<h1>One</h1><img src="b.jpg" alt="A kitten asleep on a .jpg printout of herself">') == []


def test_a_heading_may_step_back_up_any_number_of_levels():
    assert problems_of("<h1>A</h1><h2>B</h2><h3>C</h3><h4>D</h4><h2>E</h2>") == []


# A whole site

def test_the_rules_for_indexed_pages(tmp_path):
    site = write(tmp_path, {
        "index.html": html("<h1>Home</h1>", title="Home", head=kept("/")),
        "kittens.html": html("<h1>Kittens</h1>", title="Kittens", head=kept("/kittens", "All about kittens.")),
    })
    report = check(site, TAGS)
    assert report.ok, report.problems
    assert (report.pages, report.stubs) == (2, 0)


def test_a_finished_page_needs_a_description_but_a_placeholder_does_not(tmp_path):
    site = write(tmp_path, {
        "index.html": html("<h1>Home</h1>", title="Home", head=kept("/", None)),
        "kittens.html": html("<section data-placeholder><h1>Kittens</h1></section>", title="Kittens", head=kept("/kittens", None)),
    })
    assert check(site, TAGS).problems == ["index.html: a finished page needs a description."]


def test_shared_titles_and_descriptions_are_reported_once_with_every_page(tmp_path):
    site = write(tmp_path, {
        "a.html": html("<h1>A</h1>", title="Same", head=kept("/a", "Same words.")),
        "b.html": html("<h1>B</h1>", title="Same", head=kept("/b", "Same  words.")),
    })
    assert check(site, TAGS).problems == [
        "a.html, b.html: these pages share the title 'Same'. Each page needs its own.",
        "a.html, b.html: these pages share the description 'Same words.'. Each page needs its own.",
    ]


def test_ownership_tags_must_be_on_every_indexed_page_with_the_configured_value(tmp_path):
    site = write(tmp_path, {
        "a.html": html("<h1>A</h1>", title="A", head='<link rel="canonical" href="https://www.example.com/a"><meta name="description" content="A.">'),
        "b.html": html("<h1>B</h1>", title="B", head=kept("/b", "B.").replace('content="abc"', 'content="xyz"')),
    })
    found = check(site, TAGS).problems
    assert "a.html: the ownership tag google-site-verification should appear once with the value in _config.yml. Found: nothing." in found
    assert any(problem.startswith("b.html: the ownership tag") and "['xyz']" in problem for problem in found)


def test_stubs_are_skipped_and_preview_only_pages_are_exempt_from_the_indexing_rules(tmp_path):
    site = write(tmp_path, {
        "old.html": '<!DOCTYPE html><html><head><meta http-equiv="refresh" content="0; url=/new"></head><body>Moved</body></html>',
        "preview-map.html": html("<h1>Map</h1>", title="Map"),
        "spike/file.html": html("<h1>Test</h1>", title="Map"),
    })
    report = check(site, TAGS)
    assert report.ok, report.problems
    assert (report.pages, report.stubs) == (2, 1)


def test_a_missing_folder_is_a_problem_not_a_pass(tmp_path):
    assert "is not a folder" in check(tmp_path / "nowhere", TAGS).problems[0]


# The real site

def test_the_tags_come_from_the_settings():
    assert set(verification_tags(ROOT)) == {"google-site-verification", "msvalidate.01", "facebook-domain-verification"}


def test_the_preview_build_and_a_finished_production_build_pass(preview_site, launch_ready):
    for site in (preview_site, launch_ready[1]):
        report = check(site, verification_tags(ROOT))
        assert report.problems == []
    assert report.pages == 19 and report.stubs == 8, "production: the kept pages and the stubs, nothing else"
    here = len(kittens_here(ROOT))
    assert report.images == 2 + 2 * here, "the two photos on Home, and each kitten that is still here on both kitten pages"


def test_command_line(preview_site, tmp_path, capsys):
    assert check_html.main(["--site", str(preview_site), "--report", str(tmp_path / "html.md")]) == 0
    assert (tmp_path / "html.md").read_text().startswith("## Markup check\n\n**Passed.** 27 pages")
    write(tmp_path / "bad", {"index.html": html("<h1>A</h1><h1>B</h1>")})
    assert check_html.main(["--site", str(tmp_path / "bad")]) == 1
    assert "**Failed: 1 problem.**" in capsys.readouterr().out
