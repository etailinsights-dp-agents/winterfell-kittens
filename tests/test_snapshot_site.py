"""scripts/snapshot_site.py, run against a small local site that stands in for Wix.

The stand-in proves the script's own logic: what it requests, saves, extracts and
reports. How the real Wix site answers is only known once the script has run
against it, which the snapshot workflow does.
"""

from __future__ import annotations

import contextlib
import functools
import gzip
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

import snapshot_site as snap
from conftest import ROOT
from site_config import Entry

MEDIA = "3c8fe6_" + "a" * 32 + "~mv2.jpg"
MEDIA_2 = "3c8fe6_" + "b" * 32 + "~mv2.png"
STOCK = "11062b_" + "c" * 32 + "~mv2.jpg"
ICON = "d" * 32 + ".png"

ENTRIES = [
    Entry(path="/", action="keep", name="Home", chunk=1),
    Entry(path="/kittens", action="keep", name="Kitten gallery", chunk=2),
    Entry(path="/adoptionapplication/waitlist", action="keep", name="Waitlist", chunk=3),
    Entry(path="/old", action="redirect", to="/kittens", was="An old page"),
]


def wix_page(origin: str, path: str, phone: bool, words: str = "Siberian kittens raised at home.") -> str:
    canonical = origin + (path if path != "/" else "")
    viewport = "width=320, user-scalable=yes" if phone else "width=device-width, initial-scale=1"
    return f"""<!DOCTYPE html><html lang="en"><head><title>Page {path} | Winterfellcats</title>
<meta name="description" content="About {path}"><meta name="viewport" content="{viewport}">
<link rel="canonical" href="{canonical}"><meta property="og:image" content="https://static.wixstatic.com/media/{MEDIA}/v1/fill/w_2500,h_1330,al_c/{MEDIA}">
<script type="application/ld+json">{{"@type":"LocalBusiness","name":"Winterfellcats"}}</script>
<script>window.data = {{"site":{{"userId":"3c8fe680-10c7-4d3e-b15a-e093ab4f9cfe"}},"imageData":{{"width":2020,"height":778,"uri":"{MEDIA_2}","name":""}}}};</script>
</head><body><header><a href="{origin}/kittens">Kittens</a><a href="https://www.instagram.com/winterfell">Instagram</a></header>
<main><h1>Heading for {path}</h1><p>{words}</p>
<img src="https://static.wixstatic.com/media/{MEDIA}/v1/fill/w_283,h_66,al_c,q_85,usm_0.66_1.00_0.01,enc_avif,quality_auto/Luna%20at%2012%20weeks.jpg" alt="Luna at 12 weeks">
<img src="https://static.wixstatic.com/media/{STOCK}/v1/fill/w_100,h_100/Dark-Background.jpg" alt="Dark-Background">
<img src="https://static.wixstatic.com/media/{ICON}/v1/fill/w_39,h_39/{ICON}" alt="Facebook">
<a href="/adoptionapplication/waitlist#fees">Join the waitlist</a><a href="mailto:hello@example.com">Email</a><a href="#top">Top</a></main>
<footer>Footer words here</footer></body></html>"""


@contextlib.contextmanager
def stand_in(extra_sitemap_paths=(), failing=(), flaky=()):
    """A local site with the same shape as the Wix one: pages, sitemaps, robots and a feed."""
    hits: dict[str, int] = {}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args) -> None:
            pass

        def do_GET(self) -> None:  # noqa: N802
            origin = f"http://127.0.0.1:{self.server.server_address[1]}"
            path, _, query = self.path.partition("?")
            hits[self.path] = hits.get(self.path, 0) + 1
            listed = [entry.path for entry in ENTRIES] + list(extra_sitemap_paths)
            if path in flaky and hits[self.path] <= 2:
                return self._send(503, "busy")
            if path in failing:
                return self._send(404, "<title>404 Error: Page Not Found</title>")
            if path == "/robots.txt":
                return self._send(200, f"User-agent: *\nAllow: /\nSitemap: {origin}/sitemap.xml\n", "text/plain")
            if path == "/blog-feed.xml":
                return self._send(200, "<rss><channel><title>Blog</title></channel></rss>", "application/rss+xml")
            if path == "/sitemap.xml":
                return self._send(200, f"<sitemapindex><sitemap><loc>{origin}/pages-sitemap.xml</loc></sitemap>"
                                       "<sitemap><loc>https://elsewhere.example/evil-sitemap.xml</loc></sitemap></sitemapindex>", "text/xml")
            if path == "/pages-sitemap.xml":
                urls = "".join(f"<url><loc>{origin}{'' if item == '/' else item}</loc><lastmod>2026-12-01</lastmod></url>" for item in listed)
                return self._send(200, f"<urlset>{urls}</urlset>", "text/xml")
            if path.startswith("/media/"):
                name = path[len("/media/"):]
                if name == MEDIA:
                    return self._send(200, "original-bytes", "image/jpeg")
                if name == f"{MEDIA_2}/v1/fit/w_4000,h_4000,q_95/{MEDIA_2}":
                    return self._send(200, "resized-bytes", "image/png")
                return self._send(403, "denied")
            if path in [entry.path for entry in ENTRIES]:
                return self._send(200, wix_page(origin, path, phone="showMobileView=true" in query))
            self._send(404, "<title>404 Error: Page Not Found</title>")

        def _send(self, status: int, body: str, content_type: str = "text/html; charset=utf-8") -> None:
            data = body.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}", hits
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


QUICK = functools.partial(snap.get, pause=0.01)


def run(out: Path, origin: str) -> list[str]:
    snap.fetch(out, origin, ENTRIES, delay=0, getter=QUICK)
    return snap.extract(out, origin, ENTRIES)


def test_slugs():
    assert snap.slug_for("/") == "index"
    assert snap.slug_for("/kittens") == "kittens"
    assert snap.slug_for("/adoptionapplication/waitlist") == "adoptionapplication__waitlist"


def test_a_clean_run_saves_every_address_in_both_layouts(tmp_path):
    with stand_in() as (origin, hits):
        problems = run(tmp_path, origin)
    assert problems == []
    saved = sorted(file.name for file in (tmp_path / "raw").glob("*.html.gz"))
    assert saved == sorted(f"{snap.slug_for(entry.path)}.{layout}.html.gz" for entry in ENTRIES for layout in ("desktop", "phone"))
    assert hits["/kittens"] == 1 and hits["/kittens?showMobileView=true"] == 1
    assert (tmp_path / "raw" / "robots.txt").read_text().startswith("User-agent")
    assert (tmp_path / "raw" / "blog-feed.xml").exists()
    assert (tmp_path / "raw" / "sitemap.xml").exists() and (tmp_path / "raw" / "sitemaps" / "pages-sitemap.xml").exists()
    assert not any("evil" in name for name in hits), "a sitemap on another host is never requested"

    log = json.loads((tmp_path / "fetch.json").read_text())
    assert log["user_agent"].startswith("winterfell-site-backup/")
    assert len([item for item in log["requests"] if item["layout"]]) == 8
    assert all(item["status"] == 200 and item["sha256"] for item in log["requests"])


def test_the_saved_page_is_byte_for_byte_what_the_site_sent(tmp_path):
    with stand_in() as (origin, _):
        run(tmp_path, origin)
        sent = wix_page(origin, "/kittens", phone=True).encode("utf-8")
    saved = gzip.decompress((tmp_path / "raw" / "kittens.phone.html.gz").read_bytes())
    assert saved == sent
    log = json.loads((tmp_path / "fetch.json").read_text())
    entry = next(item for item in log["requests"] if item["path"] == "/kittens" and item["layout"] == "phone")
    assert entry["sha256"] == snap.sha256(sent) and entry["bytes"] == len(sent)


def test_the_snapshot_records_what_search_engines_see(tmp_path):
    with stand_in() as (origin, _):
        run(tmp_path, origin)
    record = json.loads((tmp_path / "pages" / "adoptionapplication__waitlist.json").read_text())
    assert record["path"] == "/adoptionapplication/waitlist" and record["action"] == "keep"
    desktop, phone = record["layouts"]["desktop"], record["layouts"]["phone"]
    assert desktop["status"] == 200
    assert desktop["title"] == "Page /adoptionapplication/waitlist | Winterfellcats"
    assert desktop["description"] == "About /adoptionapplication/waitlist"
    assert desktop["canonical"] == origin + "/adoptionapplication/waitlist"
    assert desktop["headings"] == [{"level": 1, "text": "Heading for /adoptionapplication/waitlist"}]
    assert desktop["structured_data"] == [{"@type": "LocalBusiness", "name": "Winterfellcats"}]
    assert desktop["meta"]["viewport"] == ["width=device-width, initial-scale=1"]
    assert phone["meta"]["viewport"] == ["width=320, user-scalable=yes"]
    assert desktop["links"]["internal"] == [
        {"path": "/kittens", "text": "Kittens", "count": 1},
        {"path": "/adoptionapplication/waitlist#fees", "text": "Join the waitlist", "count": 1},
    ]
    assert desktop["links"]["external"] == [
        {"href": "https://www.instagram.com/winterfell", "text": "Instagram", "count": 1},
        {"href": "mailto:hello@example.com", "text": "Email", "count": 1},
    ]
    assert [image["media"] for image in desktop["images"]] == [MEDIA, STOCK, ICON]
    # Main: 4 words of heading, 5 of text and 3 of links ("Join the waitlistEmailTop", as a
    # browser shows links with nothing between them). The body adds 1 from the header and 3 from the footer.
    assert desktop["text_scope"] == "main" and desktop["words"] == 12 and desktop["body_words"] == 16
    text = (tmp_path / desktop["text_file"]).read_text()
    assert text.startswith("Heading for /adoptionapplication/waitlist\nSiberian kittens raised at home.")
    assert "Footer words" not in text


def test_the_image_manifest_separates_her_uploads_from_the_wix_library(tmp_path):
    with stand_in() as (origin, _):
        run(tmp_path, origin)
    manifest = json.loads((tmp_path / "images.json").read_text())
    images = {item["media"]: item for item in manifest["images"]}
    assert manifest["uploads"] == 2 and manifest["total"] == 4
    assert images[MEDIA]["kind"] == "upload"
    assert images[MEDIA]["original"] == "https://static.wixstatic.com/media/" + MEDIA
    assert images[MEDIA]["names"] == ["Luna at 12 weeks.jpg"]
    assert images[MEDIA]["alts"] == ["Luna at 12 weeks"]
    assert images[MEDIA]["pages"] == ["/", "/kittens", "/adoptionapplication/waitlist", "/old"]
    assert (images[MEDIA_2]["width"], images[MEDIA_2]["height"]) == (2020, 778), "sizes come from the page data"
    assert images[STOCK]["kind"] == "wix-library" and images[ICON]["kind"] == "wix-library"


def test_summary_and_index_cover_every_address(tmp_path):
    with stand_in() as (origin, _):
        run(tmp_path, origin)
    index = json.loads((tmp_path / "index.json").read_text())
    assert [row["path"] for row in index["addresses"]] == [entry.path for entry in ENTRIES]
    assert index["addresses"][1]["phone"]["h1"] == ["Heading for /kittens"]
    summary = (tmp_path / "SUMMARY.md").read_text()
    assert "- Addresses captured in both layouts: 4 of 4" in summary
    assert "- Addresses in the live sitemaps: 4. Not in the legacy list: 0. In the list but not in a sitemap: 0." in summary
    assert "## Needs attention\n\nNothing." in summary
    assert "| `/kittens` | Page /kittens \\| Winterfellcats | 14 characters | Heading for /kittens | 11 | 3 |" in summary


def test_the_summary_says_the_snapshot_is_private(tmp_path):
    with stand_in() as (origin, _):
        run(tmp_path, origin)
    assert "**Private. Do not commit this folder.**" in (tmp_path / "SUMMARY.md").read_text()


def test_the_public_report_gives_counts_and_no_page_content(tmp_path, capsys):
    with stand_in(extra_sitemap_paths=["/new-litter"], failing=["/old"]) as (origin, _):
        run(tmp_path, origin)
    assert snap.main(["report", "--out", str(tmp_path)]) == 0
    report = capsys.readouterr().out
    assert "- Addresses captured in both layouts: 3 of 4" in report
    assert "- Pages saved: 6, " in report
    assert "- Addresses in the live sitemaps: 5. Not in the legacy list: 1." in report
    assert "- Photos and graphics the owner uploaded: 2" in report
    assert "- /old (desktop): HTTP 404" in report
    assert "store it privately and never commit it" in report
    for content in ("Heading for", "Winterfellcats", "Siberian kittens raised", "Luna"):
        assert content not in report


def test_the_report_of_an_empty_folder_says_so(tmp_path, capsys):
    assert snap.main(["report", "--out", str(tmp_path / "nothing")]) == 0
    assert "Nothing was captured." in capsys.readouterr().out


def test_extract_gives_the_same_files_every_time(tmp_path):
    with stand_in() as (origin, _):
        run(tmp_path, origin)
        first = {file.name: file.read_bytes() for file in tmp_path.rglob("*") if file.is_file()}
        snap.extract(tmp_path, origin, ENTRIES)
    assert {file.name: file.read_bytes() for file in tmp_path.rglob("*") if file.is_file()} == first


def test_an_address_missing_from_the_list_is_reported(tmp_path):
    with stand_in(extra_sitemap_paths=["/new-litter"]) as (origin, _):
        problems = run(tmp_path, origin)
    assert problems == ["/new-litter is in the live sitemap but not in _data/legacy_urls.yml. Add it to the list."]
    sitemap = json.loads((tmp_path / "sitemap.json").read_text())
    assert sitemap["not_in_legacy_list"] == ["/new-litter"] and sitemap["not_in_sitemap"] == []
    assert {"path": "/", "lastmod": "2026-12-01", "sitemap": "pages-sitemap.xml"} in sitemap["addresses"]
    assert "- /new-litter is in the live sitemap" in (tmp_path / "SUMMARY.md").read_text()


def test_a_page_that_fails_is_reported_and_not_saved(tmp_path):
    with stand_in(failing=["/old"]) as (origin, _):
        problems = run(tmp_path, origin)
    assert "/old (desktop): HTTP 404" in problems and "/old (phone): HTTP 404" in problems
    assert "/old (desktop): no saved page. Run fetch." in problems
    assert not (tmp_path / "raw" / "old.desktop.html.gz").exists()
    assert "- Addresses captured in both layouts: 3 of 4" in (tmp_path / "SUMMARY.md").read_text()
    assert "| `/old` | not captured |" in (tmp_path / "SUMMARY.md").read_text()


def test_a_busy_server_is_asked_again(tmp_path):
    with stand_in(flaky=["/kittens"]) as (origin, hits):
        problems = run(tmp_path, origin)
    assert problems == []
    assert hits["/kittens"] == 3
    log = json.loads((tmp_path / "fetch.json").read_text())
    assert next(item for item in log["requests"] if item["path"] == "/kittens" and item["layout"] == "desktop")["attempts"] == 3


def test_a_server_that_stays_busy_is_given_up_on(tmp_path):
    with stand_in() as (origin, hits):
        answer = snap.get(origin + "/media/never", attempts=2, pause=0.01)
        dead = snap.get("http://127.0.0.1:9/nothing-listens-here", attempts=2, pause=0.01)
    assert (answer["status"], answer["attempts"]) == (403, 1), "a refusal is not retried"
    assert dead["status"] is None and dead["attempts"] == 2 and dead["error"]


def test_a_page_with_the_wrong_canonical_is_flagged(tmp_path):
    with stand_in() as (origin, _):
        snap.fetch(tmp_path, origin, ENTRIES, delay=0, getter=QUICK)
        problems = snap.extract(tmp_path, "https://www.other-site.example", ENTRIES)
    assert any("/kittens (desktop): canonical is" in problem and "may not be the real page" in problem for problem in problems)


def test_a_phone_request_that_gets_the_desktop_layout_is_flagged(tmp_path):
    with stand_in() as (origin, _):
        snap.fetch(tmp_path, origin, ENTRIES, delay=0, getter=QUICK)
        desktop = (tmp_path / "raw" / "kittens.desktop.html.gz").read_bytes()
        (tmp_path / "raw" / "kittens.phone.html.gz").write_bytes(desktop)
        problems = snap.extract(tmp_path, origin, ENTRIES)
    assert problems == ["/kittens (phone): the viewport tag is the same as on desktop (['width=device-width, initial-scale=1']). "
                        "The phone layout may not have been served."]


def test_photos_are_saved_outside_the_snapshot_with_a_fallback(tmp_path, monkeypatch):
    with stand_in() as (origin, hits):
        run(tmp_path / "snapshot", origin)
        monkeypatch.setattr(snap, "MEDIA_HOST", origin + "/media/")
        manifest = json.loads((tmp_path / "snapshot" / "images.json").read_text())
        manifest["images"].append({"media": "3c8fe6_" + "e" * 32 + "~mv2.jpg", "kind": "upload"})
        manifest["images"].append({"media": "../../etc/passwd", "kind": "upload"})
        (tmp_path / "snapshot" / "images.json").write_text(json.dumps(manifest))
        problems = snap.download_images(tmp_path / "snapshot", tmp_path / "photos", workers=2, getter=QUICK)
        again = snap.download_images(tmp_path / "snapshot", tmp_path / "photos", workers=2, getter=QUICK)
    assert (tmp_path / "photos" / MEDIA).read_bytes() == b"original-bytes"
    assert (tmp_path / "photos" / MEDIA_2).read_bytes() == b"resized-bytes"
    assert problems == again == ["3c8fe6_" + "e" * 32 + "~mv2.jpg: HTTP 403"]
    assert sorted(file.name for file in (tmp_path / "photos").iterdir()) == sorted([MEDIA, MEDIA_2, "downloaded.json"])
    assert not any("passwd" in name or "wix-library" in name or STOCK in name for name in hits)
    report = json.loads((tmp_path / "photos" / "downloaded.json").read_text())
    assert (report["saved"], report["failed"]) == (2, 1)
    assert {item["media"]: item.get("source") for item in report["files"]}[MEDIA] == "already saved"
    assert hits[f"/media/{MEDIA}"] == 1, "a saved photo is not downloaded twice"


def test_command_line_runs_fetch_and_extract_and_sets_the_exit_status(tmp_path, capsys):
    with stand_in(extra_sitemap_paths=["/new-litter"]) as (origin, _):
        (tmp_path / "_data").mkdir()
        (tmp_path / "_data" / "legacy_urls.yml").write_text(
            "- {path: /, action: keep, name: Home, chunk: 1}\n- {path: /kittens, action: keep, name: Kitten gallery, chunk: 2}\n"
            "- {path: /adoptionapplication/waitlist, action: keep, name: Waitlist, chunk: 3}\n- {path: /old, action: redirect, to: /kittens, was: Old}\n")
        (tmp_path / "_config.yml").write_text(f"url: {origin}\nproduction_url: {origin}\nbaseurl: ''\n")
        status = snap.main(["all", "--root", str(tmp_path), "--out", str(tmp_path / "snapshot"), "--delay", "0"])
    assert status == 1
    printed = capsys.readouterr().out
    assert "PROBLEM: /new-litter is in the live sitemap" in printed and "Done, with 1 problem(s)" in printed
    assert (tmp_path / "snapshot" / "SUMMARY.md").exists()


@pytest.mark.skipif(not (ROOT / "site-backup" / "kittens.html").exists(), reason="the first Wix backup has been replaced by the snapshot")
def test_media_in_a_real_wix_page_from_the_first_backup():
    found = snap.media_in((ROOT / "site-backup" / "kittens.html").read_text(encoding="utf-8", errors="replace"))
    kinds = [item["kind"] for item in found.values()]
    assert kinds.count("upload") >= 30 and kinds.count("wix-library") >= 3
    assert all(media.startswith("3c8fe6_") for media, item in found.items() if item["kind"] == "upload")
    assert any(item.get("names") for item in found.values())
