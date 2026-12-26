"""scripts/launch_report.py: what still blocks a production build."""

from __future__ import annotations

import yaml

import launch_report
from conftest import ROOT, add_page, open_blockers, photo_slots, unbuilt


def expected_summary() -> str:
    """The summary line, counted from the source files instead of from the build."""
    facts = len(yaml.safe_load((ROOT / "_config.yml").read_text(encoding="utf-8"))["confirm"])
    slots = photo_slots(ROOT)
    count = launch_report.count
    return (f"**Not ready: {count(open_blockers(ROOT), 'blocker')}.** A production build stops while any remain: "
            f"{count(len(unbuilt(ROOT)), 'page')} to build, {count(facts, 'fact')} to confirm, "
            f"{count(sum(slots.values()), 'photo')} to add on {count(len(slots), 'page')}.")


def test_the_repo_today_is_blocked_and_says_by_what():
    state, markdown = launch_report.report(ROOT)
    assert state == "blocked"
    assert expected_summary() in markdown
    assert "18 pages to build, 3 facts to confirm, 2 photos to add on 1 page." in markdown, "the state after Chunk 1"
    assert "- Unconfirmed in _config.yml: title. Gate G1: the one business name used everywhere" in markdown
    assert "- Not built yet: /availablekittens (Available Kittens, chunk 2)" in markdown
    assert "The site was not built" not in markdown


def test_blocked_only_fails_when_strict(capsys, tmp_path):
    assert launch_report.main(["--report", str(tmp_path / "launch.md")]) == 0
    assert launch_report.main(["--strict"]) == 1
    assert (tmp_path / "launch.md").read_text().startswith("## Launch readiness")
    assert expected_summary() in capsys.readouterr().out


def test_a_finished_site_is_ready(launch_ready):
    state, markdown = launch_report.report(launch_ready[0])
    assert state == "ready"
    assert "**Ready.** The production build succeeds and every address checks out." in markdown
    assert launch_report.main(["--strict", "--root", str(launch_ready[0])]) == 0


def test_a_build_that_breaks_for_another_reason_always_fails(scratch):
    add_page(scratch, "/book-online")
    state, markdown = launch_report.report(scratch)
    assert state == "broken"
    assert "not because of an open launch blocker" in markdown
    assert "/book-online is retired, but pages/book-online.md answers at /book-online" in markdown
    assert launch_report.main(["--root", str(scratch)]) == 1


def test_a_production_build_that_passes_but_fails_the_url_check_is_broken(launch_ready, tmp_path):
    import shutil
    source = shutil.copytree(launch_ready[0], tmp_path / "source")
    (source / "pages" / "kittens.md").write_text(
        "---\nlayout: default\ntitle: Kittens\npermalink: /kittens\n---\n<a href=\"/nowhere\">A broken link</a>\n", encoding="utf-8")
    state, markdown = launch_report.report(source)
    assert state == "broken"
    assert "the URL check finds 1 problem." in markdown and "link to /nowhere is broken" in markdown
