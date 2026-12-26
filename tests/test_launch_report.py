"""scripts/launch_report.py: what still blocks a production build."""

from __future__ import annotations

import launch_report
from conftest import ROOT, add_page, add_photo, kittens_without_photo, open_blockers, open_questions, photos_to_come, unbuilt


def expected_summary() -> str:
    """The summary line, counted from the source files instead of from the build."""
    count = launch_report.count
    return (f"**Not ready: {count(open_blockers(ROOT), 'blocker')}.** A production build stops while any remain: "
            f"{count(len(unbuilt(ROOT)), 'page')} to build, {count(open_questions(ROOT), 'fact')} to confirm, "
            f"{count(photos_to_come(ROOT), 'photo')} to add.")


def test_the_repo_today_is_blocked_and_says_by_what():
    state, markdown = launch_report.report(ROOT)
    assert state == "blocked"
    assert expected_summary() in markdown
    assert "16 pages to build, 10 facts to confirm, 19 photos to add." in markdown, "the state after Chunk 2"
    assert "- Unconfirmed in _config.yml: title. Gate G1: the one business name used everywhere" in markdown
    assert "- Unconfirmed in _data/site.yml: go_home_age_weeks. Fact sheet:" in markdown
    assert "- Unconfirmed in _data/kittens.yml: Laima. The Available Kittens page on Wix gives her color as" in markdown
    assert "- Unconfirmed in _data/litters.yml: E.2. The Wix page says this litter was born on February 6, 2025." in markdown
    assert "- Unconfirmed on /availablekittens: description. The description of the Wix page was not captured" in markdown
    assert "- Unconfirmed on /kittens: valentina. The Wix page lists a kitten named Valentina" in markdown
    assert "- Not built yet: /adoptionapplication (Adoption, chunk 3)" in markdown
    waiting = kittens_without_photo(ROOT)
    assert len(waiting) == 17
    assert f"- Photo to come: 17 for kittens still here ({', '.join(waiting)})" in markdown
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
    (source / "pages" / "faqs.md").write_text(
        "---\nlayout: default\ntitle: FAQ\npermalink: /faqs\n---\n<a href=\"/nowhere\">A broken link</a>\n", encoding="utf-8")
    state, markdown = launch_report.report(source)
    assert state == "broken"
    assert "the URL check finds 1 problem." in markdown and "link to /nowhere is broken" in markdown


def test_a_photo_that_is_not_ready_to_be_public_breaks_the_report(scratch):
    add_photo(scratch, "kittens/too-large.jpg", size=(2400, 1800))
    state, markdown = launch_report.report(scratch)
    assert state == "broken"
    assert "1 photo problem must be fixed before the site can be built." in markdown
    assert "photos/kittens/too-large.jpg: is 2400 by 1800 px" in markdown
