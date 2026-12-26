"""What the Jekyll build must do with the legacy address list and the settings."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from conftest import ROOT, add_page, build, edit_yaml, output
from page_facts import read_page
from site_config import load_legacy, load_spike, output_file

LEGACY = load_legacy(ROOT)
KEPT = [entry for entry in LEGACY if entry.keep]
RETIRED = [entry for entry in LEGACY if not entry.keep]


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
def test_kept_address_gets_a_placeholder_with_the_live_canonical(preview_site, entry):
    facts = page(preview_site, entry.path)
    assert facts.canonical == "https://www.winterfellsiberiankittens.com" + entry.path
    assert facts.marker("data-placeholder") is not None
    assert facts.noindex
    assert facts.refresh is None


@pytest.mark.parametrize("entry", RETIRED, ids=lambda entry: entry.path)
def test_retired_address_forwards_at_once(preview_site, entry):
    facts = page(preview_site, entry.path)
    assert facts.refresh == (0, "/winterfell-kittens" + entry.to)
    assert facts.canonical == "https://www.winterfellsiberiankittens.com" + entry.to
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
    assert "Before launch (20)" in html
    assert "Unconfirmed in _config.yml: title" in html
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
                      "Not built yet: /post/welcoming-your-winterfell-siberian-kitten-home", "The site was not built (20 problems).", staging=False)
    assert "Not built yet: /sold-litter-a" not in text, "retired addresses are not blockers"


def test_production_build_succeeds_once_everything_is_finished(launch_ready):
    _, site = launch_ready
    for entry in KEPT:
        facts = page(site, entry.path)
        assert facts.canonical == "https://www.winterfellsiberiankittens.com" + entry.path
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
    add_page(scratch, "/kittens", body="The kitten gallery.")
    process = build(scratch, tmp_path / "out", staging=True)
    assert process.returncode == 0, output(process)
    assert "19 kept (1 built)" in output(process)
    facts = page(tmp_path / "out", "/kittens")
    assert facts.marker("data-placeholder") is None
    assert "The kitten gallery." in facts.text
    assert facts.canonical == "https://www.winterfellsiberiankittens.com/kittens"
    preview_map = (tmp_path / "out" / "preview-map.html").read_text(encoding="utf-8")
    assert "Before launch (19)" in preview_map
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
