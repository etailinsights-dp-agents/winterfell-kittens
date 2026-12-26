"""scripts/page_facts.py: reading the search-relevant facts out of a page."""

from __future__ import annotations

import pytest

from conftest import ROOT
from page_facts import read_page, words_in

PAGE = """<!DOCTYPE html>
<html lang="en-US">
<head>
  <meta charset="utf-8">
  <title>  Adoption |
     Winterfellcats </title>
  <meta name="Description" content="How adoption works &amp; what it costs.">
  <meta name="robots" content="noindex, nofollow">
  <meta property="og:title" content="Adoption">
  <meta name="google-site-verification" content="abc123">
  <link rel="canonical" href="https://www.example.com/adoptionapplication">
  <link rel="stylesheet" href="/base/assets/css/site.css">
  <link rel="alternate" type="application/rss+xml" href="/blog-feed.xml">
  <script type="application/ld+json">{"@type": "LocalBusiness", "name": "Winterfellcats"}</script>
  <script type="application/ld+json">{not json</script>
  <script>var title = "<title>Not this</title>";</script>
  <style>h1 { color: red; }</style>
</head>
<body>
  <header><nav><a href="/kittens">Kittens</a><a href="https://tica.org/">TICA</a></nav></header>
  <svg><title>Icon title</title><text>Icon text</text></svg>
  <main>
    <h1>Adopt a <span>Siberian</span> <em>kitten</em></h1>
    <p>First&nbsp;paragraph.</p><p>Second <b>bold</b>word.</p>
    <h2><div>Fees</div><div>and deposits</div></h2>
    <ul><li>One</li><li>Two</li></ul>
    <img src="a.jpg" alt="A kitten"><img src="b.jpg" alt=""><img src="c.jpg">
    <noscript>Enable JavaScript</noscript>
    <template><p>Template text</p></template>
    <a href="#top">Back<br>to top</a>
  </main>
  <footer><p data-spike-file="spike/both.html">Footer &copy; 2026</p><section data-placeholder></section></footer>
  <script src="/app.js"></script>
</body>
</html>"""


@pytest.fixture(scope="module")
def facts():
    return read_page(PAGE)


def test_head_facts(facts):
    assert facts.lang == "en-US"
    assert facts.title == "Adoption | Winterfellcats"
    assert facts.description == "How adoption works & what it costs."
    assert facts.canonical == "https://www.example.com/adoptionapplication"
    assert facts.robots == "noindex, nofollow" and facts.noindex
    assert facts.meta_value("og:title") == "Adoption"
    assert facts.meta_value("google-site-verification") == "abc123"
    assert facts.stylesheets == ["/base/assets/css/site.css"]
    assert facts.scripts == ["/app.js"]


def test_structured_data_is_parsed_and_broken_blocks_are_kept(facts):
    assert facts.structured_data == [{"@type": "LocalBusiness", "name": "Winterfellcats"}, {"unparsed": "{not json"}]


def test_headings_keep_inline_text_together_and_split_blocks(facts):
    assert facts.headings == [(1, "Adopt a Siberian kitten"), (2, "Fees and deposits")]
    assert facts.headings_at(1) == ["Adopt a Siberian kitten"]


def test_text_skips_scripts_styles_icons_and_templates(facts):
    for hidden in ("Not this", "color: red", "Icon title", "Icon text", "Enable JavaScript", "Template text", "LocalBusiness"):
        assert hidden not in facts.text
    assert facts.text.splitlines()[:2] == ["KittensTICA", "Adopt a Siberian kitten"]


def test_blocks_start_new_lines_and_inline_tags_do_not_split_words(facts):
    lines = facts.main_text.splitlines()
    assert lines == ["Adopt a Siberian kitten", "First paragraph.", "Second boldword.", "Fees", "and deposits", "One", "Two", "Back", "to top"]
    assert "Footer" in facts.text and "Footer" not in facts.main_text
    assert "Kittens" not in facts.main_text


def test_links_images_and_markers(facts):
    assert facts.anchors == [("/kittens", "Kittens"), ("https://tica.org/", "TICA"), ("#top", "Back to top")]
    assert [image["alt"] for image in facts.images] == ["A kitten", "", None]
    assert facts.marker("data-spike-file") == "spike/both.html"
    assert facts.marker("data-placeholder") == ""
    assert facts.marker("data-other") is None


@pytest.mark.parametrize("content, expected", [
    ("0; url=/kittens", (0, "/kittens")),
    ("0;URL='/base/kittens'", (0, "/base/kittens")),
    ("5; url=https://example.com/a?b=c", (5, "https://example.com/a?b=c")),
    ("30", None),
])
def test_meta_refresh(content, expected):
    assert read_page(f'<html><head><meta http-equiv="refresh" content="{content}"></head><body></body></html>').refresh == expected


def test_a_page_without_noindex_or_canonical():
    facts = read_page("<html><head><title>T</title><meta name='robots' content='index, follow'></head><body><p>Hi</p></body></html>")
    assert not facts.noindex
    assert facts.canonical is None and facts.description is None and facts.refresh is None
    assert facts.main_text == "" and facts.text == "Hi"


def test_words_are_lower_case_without_punctuation():
    assert words_in("FAQ's: 12-week kittens, café &amp; more!") == ["faq's", "12", "week", "kittens", "café", "amp", "more"]


@pytest.mark.skipif(not (ROOT / "site-backup" / "index.html").exists(), reason="the first Wix backup has been replaced by the snapshot")
def test_a_real_wix_page_from_the_first_backup():
    facts = read_page((ROOT / "site-backup" / "index.html").read_text(encoding="utf-8", errors="replace"))
    assert facts.title == "WinterfellCats | Siberian cat breeder"
    assert facts.canonical == "https://www.winterfellsiberiankittens.com"
    assert facts.headings_at(1) == ["WinterfellCats Siberian Kittens", "1 Year Health Guarantee"]
    assert [level for level, _ in facts.headings].count(6) == 9
    assert [block["@type"] for block in facts.structured_data] == ["WebSite", "LocalBusiness", "WebSite"]
    assert facts.meta_value("google-site-verification") and facts.meta_value("msvalidate.01")
    assert len(facts.images) == 20 and not facts.noindex
    assert facts.main_text.startswith("WinterfellCats Siberian Kittens\n")
