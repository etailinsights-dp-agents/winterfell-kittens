"""What the Jekyll build must do with the legacy address list and the settings."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

import re

from conftest import ROOT, add_page, build, edit_yaml, open_blockers, output, photo_slots, unbuilt
from page_facts import read_page
from site_config import load_legacy, load_spike, output_file

LEGACY = load_legacy(ROOT)
KEPT = [entry for entry in LEGACY if entry.keep]
RETIRED = [entry for entry in LEGACY if not entry.keep]
UNBUILT = unbuilt(ROOT)  # read from the source files, not from the build under test
CONFIG = yaml.safe_load((ROOT / "_config.yml").read_text(encoding="utf-8"))
LIVE = "https://www.winterfellsiberiankittens.com"


def page(site: Path, url: str):
    return read_page((site / output_file(url)).read_text(encoding="utf-8"))


def legacy_file(source: Path) -> Path:
    return source / "_data" / "legacy_urls.yml"


def fails_with(source: Path, tmp_path: Path, *messages: str, staging: bool = True) -> str:
    process = build(source, tmp_path / "out", staging=staging)
    text = output(process)
    assert process.returncode != 0, "the build should have stopped\n" + text
    for message in messages:
        assert message in text, f"missing {message!r} in:\n{text}"
    assert not (tmp_path / "out" / "index.html").exists(), "a stopped build must not write the site"
    return text


# The list itself

def test_the_list_holds_the_27_live_addresses():
    assert len(LEGACY) == 27
    assert len(KEPT) == 19
    assert len(RETIRED) == 8
    assert len({entry.path for entry in LEGACY}) == 27


# Preview build

def test_preview_build_answers_on_every_address(preview_site):
    for entry in LEGACY:
        assert (preview_site / output_file(entry.path)).is_file(), entry.path


@pytest.mark.parametrize("entry", KEPT, ids=lambda entry: entry.path)
def test_kept_address_answers_with_the_live_canonical_and_is_a_placeholder_until_built(preview_site, entry):
    facts = page(preview_site, entry.path)
    assert facts.canonical == LIVE + entry.path
    assert (facts.marker("data-placeholder") is not None) == (entry.path in UNBUILT)
    assert facts.noindex
    assert facts.refresh is None


def test_the_chunks_built_so_far():
    assert "/" not in UNBUILT, "Chunk 1 builds the home page"
    assert len(UNBUILT) == 18


@pytest.mark.parametrize("entry", RETIRED, ids=lambda entry: entry.path)
def test_retired_address_forwards_at_once(preview_site, entry):
    facts = page(preview_site, entry.path)
    assert facts.refresh == (0, "/winterfell-kittens" + entry.to)
    assert facts.canonical == LIVE + entry.to
    assert facts.noindex, "on the preview even a stub is hidden from search"


def test_a_page_and_the_folder_of_its_child_are_both_built(preview_site):
    assert (preview_site / "adoptionapplication.html").is_file()
    assert (preview_site / "adoptionapplication" / "waitlist.html").is_file()
    assert (preview_site / "sold-litters-b-i.html").is_file()
    assert (preview_site / "sold-litters-b-i" / "kittensocialziation.html").is_file()
    assert not (preview_site / "adoptionapplication" / "index.html").exists()


def test_the_blog_post_is_a_real_post_at_its_wix_address(preview_site):
    slug = "welcoming-your-winterfell-siberian-kitten-home-tips-for-a-smooth-transition"
    assert (ROOT / "_posts" / f"2025-09-01-{slug}.md").is_file()
    assert (preview_site / "post" / f"{slug}.html").is_file()


def test_preview_pages_carry_the_banner_and_load_the_stylesheet_under_the_base(preview_site):
    html = (preview_site / "kittens.html").read_text(encoding="utf-8")
    assert "preview-banner" in html
    assert 'href="/winterfell-kittens/assets/css/preview.css"' in html
    assert (preview_site / "assets" / "css" / "preview.css").is_file()


def test_preview_map_lists_every_address_and_every_blocker(preview_site):
    html = (preview_site / "preview-map.html").read_text(encoding="utf-8")
    for entry in LEGACY:
        assert f">{entry.path}</a>" in html, entry.path
    assert f"Before launch ({open_blockers(ROOT)})" in html
    assert "Unconfirmed in _config.yml: title" in html
    assert "Not built yet: /availablekittens" in html
    for address, count in photo_slots(ROOT).items():
        assert f"Photo to come: {count} on {address}" in html
    assert read_page(html).canonical is None, "a preview-only page names no live address"


def test_spike_pages_exist_on_the_preview_only(preview_site, launch_ready):
    for permalink in load_spike(ROOT):
        facts = page(preview_site, permalink)
        assert facts.marker("data-spike-file") == output_file(permalink)
        assert facts.canonical is None
    assert not (launch_ready[1] / "spike").exists()


# Production build

def test_production_build_stops_while_anything_is_unfinished(tmp_path):
    text = fails_with(ROOT, tmp_path, "Unconfirmed in _config.yml: title", "Not built yet: /availablekittens",
                      "Not built yet: /post/welcoming-your-winterfell-siberian-kitten-home",
                      f"The site was not built ({open_blockers(ROOT)} problems).", staging=False)
    assert "Not built yet: /sold-litter-a" not in text, "retired addresses are not blockers"
    assert "Not built yet: / " not in text, "the home page is built"


def test_production_build_succeeds_once_everything_is_finished(launch_ready):
    _, site = launch_ready
    for entry in KEPT:
        facts = page(site, entry.path)
        assert facts.canonical == LIVE + entry.path
        assert facts.marker("data-placeholder") is None
        assert not facts.noindex, entry.path
    for entry in RETIRED:
        facts = page(site, entry.path)
        assert facts.refresh == (0, entry.to), "no base path in production"
        assert not facts.noindex
    assert not (site / "preview-map.html").exists()
    assert not any("preview-banner" in file.read_text(encoding="utf-8") for file in site.rglob("*.html"))


def test_one_unconfirmed_fact_alone_stops_production(launch_ready, tmp_path):
    source, _ = launch_ready
    edit_yaml(source / "_config.yml", lambda config: config.update(confirm={"title": "Gate G1"}))
    try:
        fails_with(source, tmp_path, "Unconfirmed in _config.yml: title", "The site was not built (1 problem).", staging=False)
    finally:
        edit_yaml(source / "_config.yml", lambda config: config.pop("confirm"))


# Settings that contradict each other

def test_preview_flag_at_the_live_address_is_refused(scratch, tmp_path):
    edit_yaml(scratch / "_config.staging.yml", lambda config: config.update(url="https://www.winterfellsiberiankittens.com"))
    fails_with(scratch, tmp_path, "staging is on but url is the live address")


def test_another_address_without_the_preview_flag_is_refused(scratch, tmp_path):
    edit_yaml(scratch / "_config.staging.yml", lambda config: config.pop("staging"))
    fails_with(scratch, tmp_path, "but staging is off", "A production build is served from the root")


def test_a_malformed_base_path_is_refused(scratch, tmp_path):
    edit_yaml(scratch / "_config.staging.yml", lambda config: config.update(baseurl="winterfell-kittens/"))
    fails_with(scratch, tmp_path, "baseurl must be empty or start with a slash")


# Mistakes in the list

@pytest.mark.parametrize("change, message", [
    (lambda data: data.append(dict(data[1])), "/availablekittens is listed 2 times"),
    (lambda data: data[-1].update(to="/nowhere"), "redirects to /nowhere, which is not a kept address"),
    (lambda data: data[-1].update(to="/sold-litter-a"), "redirects to /sold-litter-a, which is not a kept address"),
    (lambda data: data[1].update(action="keeep"), "action must be keep or redirect"),
    (lambda data: data[1].update(acton="keep"), "unknown field(s) acton"),
    (lambda data: data[1].update(path="/availablekittens/"), "must look like /name"),
    (lambda data: data[1].update(path="/AvailableKittens"), "must look like /name"),
    (lambda data: data[1].update(path="/availablekittens.html"), "must look like /name"),
    (lambda data: data[1].pop("name"), "/availablekittens: name is missing"),
    (lambda data: data[1].update(chunk=9), "chunk must be a number from 1 to 8"),
    (lambda data: data[-1].pop("to"), "/coming-soon-02: to is missing"),
    (lambda data: data[0].update(folder_style=True), "the home page cannot be folder_style"),
], ids=["duplicate", "target-missing", "target-retired", "bad-action", "typo-in-field", "trailing-slash",
        "upper-case", "html-suffix", "no-name", "bad-chunk", "no-target", "home-folder-style"])
def test_a_mistake_in_the_list_stops_the_build(scratch, tmp_path, change, message):
    edit_yaml(legacy_file(scratch), change)
    fails_with(scratch, tmp_path, message)


def test_an_empty_list_stops_the_build(scratch, tmp_path):
    legacy_file(scratch).write_text("[]\n", encoding="utf-8")
    fails_with(scratch, tmp_path, "must be a list of addresses")


def test_a_real_page_on_a_retired_address_stops_the_build(scratch, tmp_path):
    add_page(scratch, "/book-online")
    fails_with(scratch, tmp_path, "/book-online is retired, but pages/book-online.md answers at /book-online")


def test_a_kept_page_built_in_the_wrong_form_stops_the_build(scratch, tmp_path):
    add_page(scratch, "/kittens/", name="kittens")
    fails_with(scratch, tmp_path, "answers at /kittens/, but the list expects /kittens")


def test_a_missing_layout_stops_the_build(scratch, tmp_path):
    (scratch / "_layouts" / "redirect.html").unlink()
    fails_with(scratch, tmp_path, "Layout _layouts/redirect.html is missing")


# Pages arriving in later chunks

def test_a_real_page_replaces_its_placeholder(scratch, tmp_path):
    before = open_blockers(scratch)
    add_page(scratch, "/kittens", body="<h1>Kitten gallery</h1>\n<p>The kitten gallery.</p>")
    process = build(scratch, tmp_path / "out", staging=True)
    assert process.returncode == 0, output(process)
    assert f"19 kept ({19 - len(UNBUILT) + 1} built)" in output(process)
    facts = page(tmp_path / "out", "/kittens")
    assert facts.marker("data-placeholder") is None
    assert "The kitten gallery." in facts.text
    assert facts.canonical == LIVE + "/kittens"
    preview_map = (tmp_path / "out" / "preview-map.html").read_text(encoding="utf-8")
    assert f"Before launch ({before - 1})" in preview_map
    assert "Not built yet: /kittens (" not in preview_map


def test_folder_style_fallback_builds_an_index_and_stubs_follow_it(scratch, tmp_path):
    def switch(data):
        next(item for item in data if item["path"] == "/adoptionapplication")["folder_style"] = True
    edit_yaml(legacy_file(scratch), switch)
    process = build(scratch, tmp_path / "out", staging=True)
    assert process.returncode == 0, output(process)
    site = tmp_path / "out"
    assert (site / "adoptionapplication" / "index.html").is_file()
    assert not (site / "adoptionapplication.html").exists()
    assert (site / "adoptionapplication" / "waitlist.html").is_file(), "the page beneath never moves"
    assert page(site, "/adoptionapplication/").canonical == "https://www.winterfellsiberiankittens.com/adoptionapplication/"
    assert page(site, "/book-online").refresh == (0, "/winterfell-kittens/adoptionapplication/")


def test_config_files_differ_only_in_the_three_preview_keys():
    staging = yaml.safe_load((ROOT / "_config.staging.yml").read_text(encoding="utf-8"))
    assert sorted(staging) == ["baseurl", "staging", "url"]
    production = yaml.safe_load((ROOT / "_config.yml").read_text(encoding="utf-8"))
    assert production["url"] == production["production_url"] == "https://www.winterfellsiberiankittens.com"
    assert production["baseurl"] == ""
    assert "staging" not in production


# The home page (Chunk 1)

def test_home_keeps_what_search_engines_read_on_the_wix_page(preview_site):
    home = page(preview_site, "/")
    assert home.title == "WinterfellCats | Siberian cat breeder"
    assert home.description.startswith("Winterfellcats Siberian Cats specializes in healthy,")
    assert home.headings_at(1) == [CONFIG["title"]], "one top heading, printed from the one business name"
    assert "1 year health guarantee" in [text.lower() for _, text in home.headings]
    assert home.lang == "en"


def test_home_carries_the_business_markup_from_the_settings(preview_site):
    blocks = {block["@type"]: block for block in page(preview_site, "/").structured_data}
    assert sorted(blocks) == ["LocalBusiness", "WebSite"]
    assert blocks["WebSite"] == {"@context": "https://schema.org", "@type": "WebSite", "name": CONFIG["title"], "url": LIVE + "/"}
    business = blocks["LocalBusiness"]
    assert business["name"] == CONFIG["title"]
    assert business["url"] == LIVE + "/", "the markup names the live site on the preview too"
    assert business["address"] == {"@type": "PostalAddress", "addressLocality": "Apex", "addressRegion": "NC", "addressCountry": "US"}
    assert business["sameAs"] == [account["url"] for account in CONFIG["social"]]
    assert page(preview_site, "/kittens").structured_data == [], "only the home page carries it"


def test_every_page_carries_the_tags_that_prove_ownership(preview_site, launch_ready):
    for site in (preview_site, launch_ready[1]):
        for entry in KEPT:
            facts = page(site, entry.path)
            for name, value in CONFIG["verification"].items():
                assert facts.meta_values(name) == [value], f"{entry.path}: {name}"


def test_sharing_tags_name_the_page_and_a_picture_that_exists(preview_site):
    home = page(preview_site, "/")
    assert home.meta_value("og:title") == home.title
    assert home.meta_value("og:url") == LIVE + "/"
    assert home.meta_value("og:image") == "https://etailinsights-dp-agents.github.io/winterfell-kittens/assets/img/share.jpg"
    assert (preview_site / "assets" / "img" / "share.jpg").is_file()
    assert home.meta_value("twitter:card") == "summary_large_image"


def test_the_menu_and_footer_link_every_kept_page_from_every_page(preview_site):
    wanted = {"/winterfell-kittens" + entry.url for entry in KEPT if not entry.path.startswith("/post/")}
    wanted.add("/winterfell-kittens/")
    for url in ("/", "/kittens", "/preview-parts"):
        linked = {href.split("#")[0] for href, _ in page(preview_site, url).anchors}
        assert wanted <= linked, f"{url} does not link to {sorted(wanted - linked)}"


def test_the_menu_works_without_scripts(preview_site):
    html = (preview_site / "index.html").read_text(encoding="utf-8")
    assert 'href="#footer-menu" data-menu-button' in html, "without scripts the Menu link jumps to the footer menu"
    assert 'id="footer-menu"' in html
    assert html.count("<script") == 3 and html.count('type="application/ld+json"') == 2, "one script file, loaded once"
    assert '<script src="/winterfell-kittens/assets/js/site.js" defer></script>' in html


def test_the_preview_stylesheet_and_the_parts_page_stay_off_the_live_site(preview_site, launch_ready):
    assert (preview_site / "preview-parts.html").is_file()
    assert page(preview_site, "/preview-parts").canonical is None
    live = launch_ready[1]
    assert not (live / "preview-parts.html").exists()
    for file in live.rglob("*.html"):
        assert "preview.css" not in file.read_text(encoding="utf-8"), file.name


def test_the_two_typefaces_are_served_from_the_site_itself(preview_site):
    css = (preview_site / "assets" / "css" / "site.css").read_text(encoding="utf-8")
    html = (preview_site / "index.html").read_text(encoding="utf-8")
    for name in ("jost-400-600.woff2", "cormorant-garamond-600.woff2"):
        assert (preview_site / "assets" / "fonts" / name).is_file()
        assert f"../fonts/{name}" in css
        assert f'href="/winterfell-kittens/assets/fonts/{name}" as="font" type="font/woff2" crossorigin' in html
    assert "fonts.googleapis.com" not in css + html and "fonts.gstatic.com" not in css + html
    assert (preview_site / "assets" / "fonts" / "OFL-Jost.txt").is_file(), "the license travels with the font"


# Photos still to come

def test_a_photo_slot_blocks_the_launch_and_is_listed_on_the_preview(launch_ready, tmp_path):
    source, _ = launch_ready
    file = add_page(source, "/kittens", body='<h1>Kittens</h1>\n{% include photo-slot.html what="A kitten" %}')
    try:
        fails_with(source, tmp_path, "Photo to come: 1 on /kittens", "The site was not built (1 problem).", staging=False)
        process = build(source, tmp_path / "preview", staging=True)
        assert process.returncode == 0, output(process)
        assert "Photo to come: 1 on /kittens" in (tmp_path / "preview" / "preview-map.html").read_text(encoding="utf-8")
        assert page(tmp_path / "preview", "/kittens").marker("data-photo-placeholder") is not None
    finally:
        add_page(source, "/kittens")


def test_a_photo_slot_that_arrives_through_another_part_also_blocks_the_launch(launch_ready, tmp_path):
    source, _ = launch_ready
    card = '{% include kitten-card.html name="Arya" sex="female" color="blue" born="May 1" go_home="August 1" status="available" %}'
    add_page(source, "/kittens", body="<h1>Kittens</h1>\n" + card)
    try:
        fails_with(source, tmp_path, "Photo to come on /kittens", staging=False)
    finally:
        add_page(source, "/kittens")


# Copies that must not fall behind

def test_a_new_business_name_stops_the_build_until_the_pictures_are_redrawn(scratch, tmp_path):
    edit_yaml(scratch / "_config.yml", lambda config: config.update(title="Winterfell Cats"))
    fails_with(scratch, tmp_path, "The share image and the icons were drawn with title", "Run scripts/build_brand_images.py again")


def test_a_missing_record_of_the_pictures_stops_the_build(scratch, tmp_path):
    (scratch / "_data" / "brand_images.yml").unlink()
    fails_with(scratch, tmp_path, "_data/brand_images.yml is missing")


def test_the_place_in_words_and_in_parts_must_agree(scratch, tmp_path):
    edit_yaml(scratch / "_config.yml", lambda config: config["address"].update(locality="Raleigh"))
    fails_with(scratch, tmp_path, "location must begin with the locality and region in address")


def test_a_kept_page_missing_from_the_menu_stops_the_build(scratch, tmp_path):
    edit_yaml(scratch / "_data" / "nav.yml", lambda nav: nav["footer"].pop())
    fails_with(scratch, tmp_path, "/blog is a kept page but neither the menu nor the footer in _data/nav.yml links to it")


def test_a_menu_link_to_an_address_that_is_not_kept_stops_the_build(scratch, tmp_path):
    edit_yaml(scratch / "_data" / "nav.yml", lambda nav: nav["footer"].append({"label": "Old litters", "url": "/sold-litter-a"}))
    fails_with(scratch, tmp_path, "links to /sold-litter-a, which is not a kept address")


# Links to pages

def test_a_link_to_an_address_that_is_not_kept_stops_the_build(scratch, tmp_path):
    add_page(scratch, "/kittens", body="<h1>Kittens</h1>\n<a href=\"{{ '/kitens' | page_url }}\">A typo</a>")
    fails_with(scratch, tmp_path, 'Links: /kittens links to "/kitens" with page_url, but that is not a kept address')


def test_the_menu_marks_the_page_you_are_on(preview_site):
    html = (preview_site / "kittens.html").read_text(encoding="utf-8")
    assert '<a href="/winterfell-kittens/kittens" aria-current="page">Kitten gallery</a>' in html
    assert html.count('aria-current="page"') == 1
    assert '<details class="site-nav__group is-here" name="site-nav">' in html
    home = (preview_site / "index.html").read_text(encoding="utf-8")
    assert 'class="wordmark" href="/winterfell-kittens/" aria-current="page"' in home and "is-here" not in home


def test_a_folder_style_page_is_linked_with_its_slash_everywhere(scratch, tmp_path):
    def switch(data):
        next(item for item in data if item["path"] == "/adoptionapplication")["folder_style"] = True
    edit_yaml(legacy_file(scratch), switch)
    process = build(scratch, tmp_path / "out", staging=True)
    assert process.returncode == 0, output(process)
    home = (tmp_path / "out" / "index.html").read_text(encoding="utf-8")
    assert 'href="/winterfell-kittens/adoptionapplication/"' in home
    assert 'href="/winterfell-kittens/adoptionapplication/#apply"' in home
    assert 'href="/winterfell-kittens/adoptionapplication"' not in home, "one switch in the list moves every link"
    assert 'href="/winterfell-kittens/adoptionapplication/waitlist"' in home, "the page beneath keeps its address"
