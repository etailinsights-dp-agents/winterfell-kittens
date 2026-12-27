"""scripts/check_speed.py: the limits, the middle value of several runs, and what is measured.

Lighthouse itself is not run here. Each test hands the check a stand-in for one
Lighthouse result, so the arithmetic and the limits are tested on their own. The
workflow runs the real thing on every pull request.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import check_speed
from check_speed import PAGES, SCORES, Measured, check_speed as check, judge, middle
from conftest import ROOT

BASE = "/winterfell-kittens"


def result(performance=1.0, accessibility=1.0, seo=1.0, paint=900.0, shift=0.0, weight=54_000) -> dict:
    """One Lighthouse result, reduced to the parts the check reads."""
    return {
        "categories": {"performance": {"score": performance}, "accessibility": {"score": accessibility}, "seo": {"score": seo}},
        "audits": {"largest-contentful-paint": {"numericValue": paint}, "cumulative-layout-shift": {"numericValue": shift},
                   "total-byte-weight": {"numericValue": weight}},
    }


def replay(*results):
    """A stand-in for Lighthouse that hands out the given results in turn and records what it was asked."""
    queue, asked = list(results), []

    def measure(root: Path, url: str, out: Path, staging: bool) -> dict:
        asked.append((url, staging))
        return queue.pop(0)
    return measure, asked


def test_the_limits_are_the_ones_in_the_spec():
    spec = (ROOT / "SPEC.md").read_text(encoding="utf-8")
    assert "performance 90 or higher, accessibility and SEO 95 or higher, largest paint within 2.5 s, layout shift 0.1 or lower" in spec
    assert SCORES == {"performance": 0.90, "accessibility": 0.95, "seo": 0.95}
    assert (check_speed.LARGEST_PAINT_MS, check_speed.LAYOUT_SHIFT) == (2500, 0.1)
    assert "Home transfers 1 MB or less on first load. Available Kittens transfers 1.5 MB or less" in spec
    assert "JavaScript totals 50 KB or less across the site" in spec
    assert PAGES == {"/": 1_000_000, "/availablekittens": 1_500_000, "/adoptionapplication": None}
    assert check_speed.SCRIPT_BYTES == 50_000


def test_the_middle_value_of_each_measure_is_taken_separately():
    measured = middle([result(performance=0.5, paint=4000), result(performance=0.95, paint=1000), result(performance=0.92, paint=2000, weight=60_000)], "/")
    assert measured.scores["performance"] == 0.92
    assert measured.largest_paint_ms == 2000
    assert measured.bytes == 54_000
    assert measured.runs == 3


def test_a_missing_score_counts_as_zero():
    broken = result()
    broken["categories"]["seo"]["score"] = None
    assert middle([broken], "/").scores["seo"] == 0


@pytest.mark.parametrize("kwargs, message", [
    ({"performance": 0.89}, "/: the performance score is 89, under the limit of 90."),
    ({"accessibility": 0.94}, "/: the accessibility score is 94, under the limit of 95."),
    ({"seo": 0.90}, "/: the seo score is 90, under the limit of 95."),
    ({"paint": 2600}, "/: the largest paint takes 2.6 s, over the limit of 2.5 s."),
    ({"shift": 0.25}, "/: the layout shifts by 0.25, over the limit of 0.1."),
    ({"weight": 1_200_000}, "/: the page transfers 1,200,000 bytes, over its limit of 1,000,000."),
], ids=["performance", "accessibility", "seo", "paint", "shift", "weight"])
def test_each_limit(kwargs, message):
    assert judge(middle([result(**kwargs)], "/")) == [message]


def test_values_at_the_limit_pass_and_a_page_without_a_weight_limit_is_not_weighed():
    assert judge(middle([result(performance=0.90, accessibility=0.95, seo=0.95, paint=2500, shift=0.1, weight=1_000_000)], "/")) == []
    assert judge(middle([result(weight=1_400_000)], "/availablekittens")) == []
    assert judge(middle([result(weight=9_000_000)], "/adoptionapplication")) == []


def test_only_finished_pages_are_measured_and_the_rest_are_named(preview_site):
    home = [result(), result(paint=1100), result(paint=700)]
    kittens = [result(weight=80_000), result(weight=81_000, paint=1300), result(weight=79_000)]
    measure, asked = replay(*home, *kittens)
    report = check(preview_site, ROOT, BASE, staging=True, measure=measure)
    assert report.ok, report.problems
    assert [item.path for item in report.measured] == ["/", "/availablekittens"], "Chunk 2 builds Available Kittens"
    assert report.measured[0].largest_paint_ms == 900
    assert report.waiting == ["/adoptionapplication"]
    assert [url.removeprefix("http://").split("/", 1)[1] for url, _ in asked] == ["winterfell-kittens/"] * 3 + ["winterfell-kittens/availablekittens"] * 3
    assert all(staging for _, staging in asked)
    text = check_speed.markdown(report)
    assert "| `/` | 3 | 100 | 100 | 100 | 0.9 s | 0.00 | 54 KB of 1,000 KB |" in text
    assert "| `/availablekittens` | 3 | 100 | 100 | 100 | 0.9 s | 0.00 | 80 KB of 1,500 KB |" in text
    assert "Not measured yet, because the page is still a placeholder: `/adoptionapplication`." in text


def test_a_slow_page_fails_the_check(preview_site):
    measure, _ = replay(result(paint=3000), result(paint=3100), result(paint=2000), result(), result(), result())
    report = check(preview_site, ROOT, BASE, staging=True, measure=measure)
    assert report.problems == ["/: the largest paint takes 3.0 s, over the limit of 2.5 s."]
    assert check_speed.markdown(report).startswith("## Speed check\n\n**Failed: 1 problem.**")


def test_available_kittens_is_held_to_its_own_weight_limit(preview_site):
    measure, _ = replay(result(), result(), result(), result(weight=1_600_000), result(weight=1_700_000), result(weight=1_400_000))
    report = check(preview_site, ROOT, BASE, staging=True, measure=measure)
    assert report.problems == ["/availablekittens: the page transfers 1,600,000 bytes, over its limit of 1,500,000."]


def test_a_finished_site_measures_all_three_pages(launch_ready):
    measure, asked = replay(*[result() for _ in range(3)])
    report = check(launch_ready[1], ROOT, "", staging=False, runs=1, measure=measure)
    assert [item.path for item in report.measured] == list(PAGES)
    assert report.waiting == [] and [staging for _, staging in asked] == [False, False, False]


def test_the_site_s_javascript_is_weighed_as_a_whole(preview_site, tmp_path):
    measure, _ = replay(*[result() for _ in range(6)])
    report = check(preview_site, ROOT, BASE, staging=True, measure=measure)
    assert report.script_bytes == (preview_site / "assets" / "js" / "site.js").stat().st_size < 8_000

    import shutil
    heavy = Path(shutil.copytree(preview_site, tmp_path / "heavy"))
    (heavy / "assets" / "js" / "extra.js").write_text("x" * 60_000, encoding="utf-8")
    measure, _ = replay(*[result() for _ in range(6)])
    problems = check(heavy, ROOT, BASE, staging=True, measure=measure).problems
    assert problems == [f"The site's JavaScript files total {report.script_bytes + 60_000:,} bytes, over the limit of 50,000."]


def test_a_failed_measurement_is_a_problem_not_a_pass(preview_site):
    def measure(root, url, out, staging):
        raise RuntimeError(f"Lighthouse could not measure {url}:\nChrome did not start")
    report = check(preview_site, ROOT, BASE, staging=True, measure=measure)
    assert not report.ok and "Chrome did not start" in report.problems[0]


def test_a_missing_site_or_missing_lighthouse_is_a_problem(preview_site, tmp_path):
    assert "is not a folder" in check(tmp_path / "nowhere", ROOT, "", staging=True).problems[0]
    assert check(preview_site, tmp_path, BASE, staging=True).problems == ['node_modules/.bin/lighthouse is missing. Run "npm ci" first.']
