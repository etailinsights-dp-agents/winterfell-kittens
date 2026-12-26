#!/usr/bin/env python3
"""Backs up the live Wix site and records what search engines see on each page.

  fetch     Requests every address in _data/legacy_urls.yml from the live site, in
            the desktop and the phone layout, plus the sitemaps, robots.txt and the
            blog feed. Saves each answer untouched under raw/.
  extract   Reads raw/ and writes the SEO snapshot: one JSON file and one text file
            per address, an image manifest and a summary. No network is used, so
            it can be re-run at any time and always gives the same result.
  report    Prints what was captured, as counts only, for a public run summary.
  images    Downloads every photo in the image manifest to a folder outside the repo.
  all       fetch, then extract.

THE SNAPSHOT IS PRIVATE. The Wix pages list buyers by name and town, and this
repo is public. Everything lands in site-backup/snapshot/, which git ignores.
Keep the folder in private storage. A page's facts enter the repo only when the
chunk that rebuilds the page commits them, reviewed and without those names.

Exit status 0 means all listed addresses were captured and the live sitemap
lists nothing that _data/legacy_urls.yml does not.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import html as html_module
import json
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urlsplit

from page_facts import read_page, words_in
from site_config import ROOT, Entry, load_legacy, load_settings

USER_AGENT = "winterfell-site-backup/1.0 (+https://github.com/etailinsights-dp-agents/winterfell-kittens)"
DEFAULT_OUT = ROOT / "site-backup" / "snapshot"

# Wix serves its phone layout to a desktop request that carries this parameter.
LAYOUTS = {"desktop": "", "phone": "?showMobileView=true"}

EXTRAS = {"/robots.txt": "robots.txt", "/sitemap.xml": "sitemap.xml", "/blog-feed.xml": "blog-feed.xml"}

MEDIA_HOST = "https://static.wixstatic.com/media/"
# A file in a Wix media account: six hex digits for the account, 32 for the file, ~mv2
# and an extension. The site owner's own account is the start of the page's userId.
_OWNER = re.compile(r'"userId":"([0-9a-f]{6})')
_SITE_MEDIA = re.compile(r"(?<![0-9A-Za-z_])([0-9a-f]{6}_[0-9a-f]{32}~mv2(?:_d_\d+_\d+_s_\d+_\d+)?\.[a-z0-9]{2,5})")
# A file from Wix's own library, such as a social icon.
_STOCK_MEDIA = re.compile(r"static\.wixstatic\.com/media/([0-9a-f]{32}\.[a-z0-9]{2,5})")
_VIDEO = re.compile(r"video\.wixstatic\.com/video/([0-9a-f]{6}_[0-9a-f]{32})/")
_MEDIA_ID = re.compile(r"\A[0-9a-f_]{32,39}(?:~mv2(?:_d_\d+_\d+_s_\d+_\d+)?)?\.[a-z0-9]{2,5}\Z")
# An upload served through Wix's resizer ends in the name the file was uploaded with:
#   <id>/v1/fill/w_283,h_66,.../<upload name>
_RESIZED = re.compile(r"([0-9a-f]{6}_[0-9a-f]{32}~mv2(?:_d_\d+_\d+_s_\d+_\d+)?\.[a-z0-9]{2,5})/v1/[a-z]+/[^/\"'\s]+/([^/\"'\s?]+)")
# Wix describes an upload next to its id: {"width":2020,"height":778,"uri":"<id>","name":"..."}
_DESCRIBED = re.compile(r'"uri":"([^"]{20,80})"')
_LOC = re.compile(r"<loc>\s*([^<\s]+)\s*</loc>", re.IGNORECASE)
_URL_BLOCK = re.compile(r"<url>(.*?)</url>", re.IGNORECASE | re.DOTALL)
_LASTMOD = re.compile(r"<lastmod>\s*([^<\s]+)\s*</lastmod>", re.IGNORECASE)


def slug_for(path: str) -> str:
    """A file name for an address: / is index, and inner slashes become two underscores."""
    return "index" if path == "/" else path.strip("/").replace("/", "__")


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_gzip(path: Path, data: bytes) -> None:
    """Writes data gzipped. The header carries no time, so equal data gives equal files."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as handle, gzip.GzipFile(filename="", mode="wb", fileobj=handle, mtime=0) as packed:
        packed.write(data)


# ---------------------------------------------------------------------------
# fetch
# ---------------------------------------------------------------------------

def get(url: str, timeout: float = 120.0, attempts: int = 3, pause: float = 5.0) -> dict:
    """Requests one address, trying again after a server error or a dropped connection."""
    record = {"url": url, "status": None, "final_url": None, "content_type": None, "attempts": 0,
              "error": None, "body": b""}
    for attempt in range(1, attempts + 1):
        record["attempts"] = attempt
        call = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,*/*"})
        try:
            with urllib.request.urlopen(call, timeout=timeout) as response:
                record.update(status=response.status, final_url=response.url, error=None,
                              content_type=response.headers.get("Content-Type"), body=response.read())
                return record
        except urllib.error.HTTPError as error:
            try:
                body = error.read()
            except OSError:
                body = b""
            record.update(status=error.code, final_url=error.url, error=f"HTTP {error.code}",
                          content_type=error.headers.get("Content-Type"), body=body)
            if error.code not in (429, 500, 502, 503, 504):
                return record
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            record.update(status=None, error=str(getattr(error, "reason", error)), body=b"")
        if attempt < attempts:
            time.sleep(pause * attempt)
    return record


def read_sitemaps(origin: str, getter, delay: float) -> tuple[dict, dict[str, bytes]]:
    """Follows the sitemap index and returns every address it lists, with the raw files."""
    files: dict[str, bytes] = {}
    index = getter(origin + "/sitemap.xml")
    summary = {"index_status": index["status"], "sitemaps": [], "addresses": []}
    if index["status"] != 200:
        return summary, files
    files["sitemap.xml"] = index["body"]
    text = index["body"].decode("utf-8", errors="replace")
    children = [loc for loc in _LOC.findall(text) if loc.lower().endswith(".xml")]
    documents = [(origin + "/sitemap.xml", text)] if not children else []
    for child in children:
        if urlsplit(child).scheme not in ("http", "https") or urlsplit(child).netloc != urlsplit(origin).netloc:
            continue  # only this site's own sitemaps are followed
        time.sleep(delay)
        answer = getter(child)
        name = Path(urlsplit(child).path).name
        summary["sitemaps"].append({"url": child, "status": answer["status"]})
        if answer["status"] == 200:
            files[f"sitemaps/{name}"] = answer["body"]
            documents.append((child, answer["body"].decode("utf-8", errors="replace")))
    seen: dict[str, dict] = {}
    for source, text in documents:
        for block in _URL_BLOCK.findall(text):
            loc = _LOC.search(block)
            if not loc:
                continue
            path = urlsplit(html_module.unescape(loc.group(1))).path.rstrip("/") or "/"
            lastmod = _LASTMOD.search(block)
            seen.setdefault(path, {"path": path, "lastmod": lastmod.group(1) if lastmod else None,
                                   "sitemap": Path(urlsplit(source).path).name})
    summary["addresses"] = sorted(seen.values(), key=lambda item: item["path"])
    return summary, files


def fetch(out: Path, origin: str, entries: list[Entry], delay: float = 1.0, getter=get) -> list[str]:
    """Saves every answer under out/raw and returns the problems found."""
    raw = out / "raw"
    problems: list[str] = []
    log = {"origin": origin, "user_agent": USER_AGENT, "started_at": now(), "requests": []}

    def note(path: str, layout: str | None, answer: dict, file: str | None) -> None:
        log["requests"].append({
            "path": path, "layout": layout, "url": answer["url"], "status": answer["status"],
            "final_url": answer["final_url"], "content_type": answer["content_type"],
            "bytes": len(answer["body"]), "sha256": sha256(answer["body"]) if answer["body"] else None,
            "file": file, "attempts": answer["attempts"], "error": answer["error"], "fetched_at": now(),
        })

    for entry in entries:
        for layout, query in LAYOUTS.items():
            answer = getter(origin + entry.path + query)
            file = None
            if answer["status"] == 200 and answer["body"]:
                file = f"raw/{slug_for(entry.path)}.{layout}.html.gz"
                write_gzip(out / file, answer["body"])
            else:
                problems.append(f"{entry.path} ({layout}): {answer['error'] or answer['status']}")
            note(entry.path, layout, answer, file)
            print(f"  {answer['status'] or 'ERR':>4}  {len(answer['body']):>10,}  {entry.path}{query}", flush=True)
            time.sleep(delay)

    for path, name in EXTRAS.items():
        if path == "/sitemap.xml":
            continue  # read with its child sitemaps below
        answer = getter(origin + path)
        file = None
        if answer["status"] == 200:
            file = f"raw/{name}"
            (raw / name).parent.mkdir(parents=True, exist_ok=True)
            (raw / name).write_bytes(answer["body"])
        note(path, None, answer, file)
        print(f"  {answer['status'] or 'ERR':>4}  {len(answer['body']):>10,}  {path}", flush=True)
        time.sleep(delay)

    sitemap, files = read_sitemaps(origin, getter, delay)
    for name, body in files.items():
        (raw / name).parent.mkdir(parents=True, exist_ok=True)
        (raw / name).write_bytes(body)
    listed = {entry.path for entry in entries}
    live = {item["path"] for item in sitemap["addresses"]}
    sitemap["not_in_legacy_list"] = sorted(live - listed)
    sitemap["not_in_sitemap"] = sorted(listed - live)
    if sitemap["index_status"] != 200:
        problems.append(f"/sitemap.xml: answered {sitemap['index_status']}")
    for path in sitemap["not_in_legacy_list"]:
        problems.append(f"{path} is in the live sitemap but not in _data/legacy_urls.yml. Add it to the list.")
    write_json(out / "sitemap.json", sitemap)

    log["finished_at"] = now()
    log["problems"] = problems
    write_json(out / "fetch.json", log)
    return problems


# ---------------------------------------------------------------------------
# extract
# ---------------------------------------------------------------------------

def media_in(raw_html: str) -> dict[str, dict]:
    """Every Wix media file a page mentions, anywhere in its markup or data."""
    text = html_module.unescape(raw_html).replace("%7E", "~").replace("%7e", "~").replace("\\/", "/")
    found: dict[str, dict] = {}
    owners = set(_OWNER.findall(text))
    for media in _SITE_MEDIA.findall(text):
        # Without a userId on the page every account counts as the owner's, so nothing is missed.
        mine = not owners or media[:6] in owners
        found.setdefault(media, {"media": media, "kind": "upload" if mine else "wix-library"})
    for media in _STOCK_MEDIA.findall(text):
        found.setdefault(media, {"media": media, "kind": "wix-library"})
    for video in _VIDEO.findall(text):
        found.setdefault(video, {"media": video, "kind": "video"})

    for match in _DESCRIBED.finditer(text):
        item = found.get(match.group(1))
        if item is None or "width" in item:
            continue
        start = text.rfind("{", max(0, match.start() - 400), match.start())
        end = text.find("}", match.end(), match.end() + 400)
        block = text[start:end + 1] if start != -1 and end != -1 else ""
        width = re.search(r'"width":(\d+)', block)
        height = re.search(r'"height":(\d+)', block)
        if width and height:
            item["width"], item["height"] = int(width.group(1)), int(height.group(1))

    for match in _RESIZED.finditer(text):
        item, name = found.get(match.group(1)), unquote(match.group(2))
        if item is not None and name != match.group(1):
            item.setdefault("names", set()).add(name)
    for item in found.values():
        if "names" in item:
            item["names"] = sorted(item["names"])
    return found


def facts_for(raw_html: str, origin: str) -> tuple[dict, str]:
    """The SEO facts of one page as plain data, and the text they were counted from."""
    facts = read_page(raw_html)
    host = urlsplit(origin).netloc

    meta: dict[str, list[str]] = {}
    for key, value in facts.meta:
        meta.setdefault(key, []).append(value)

    internal: dict[tuple[str, str], int] = {}
    external: dict[tuple[str, str], int] = {}
    for href, text in facts.anchors:
        if not href or href.startswith("#"):
            continue  # a spot on the same page
        parts = urlsplit(href)
        if parts.scheme in ("http", "https") and parts.netloc != host:
            external[(href, text)] = external.get((href, text), 0) + 1
        elif parts.scheme in ("", "http", "https") and (parts.path or parts.netloc):
            path = parts.path.rstrip("/") or "/"
            path += f"#{parts.fragment}" if parts.fragment else ""
            internal[(path, text)] = internal.get((path, text), 0) + 1
        else:  # mailto:, tel: and the like
            external[(href, text)] = external.get((href, text), 0) + 1

    images = []
    for image in facts.images:
        text = html_module.unescape(image["src"]).replace("%7E", "~")
        media = _SITE_MEDIA.search(text) or _STOCK_MEDIA.search(text)
        images.append({"media": media.group(1) if media else None, "alt": image["alt"],
                       "width": image["width"], "height": image["height"],
                       "src": None if media else image["src"][:300]})

    scope = "main" if facts.main_text else "body"
    text = facts.main_text or facts.text
    data = {
        "lang": facts.lang,
        "title": facts.title,
        "description": facts.description,
        "canonical": facts.canonical,
        "robots": facts.robots,
        "meta": meta,
        "link_tags": [{"rel": rel, "href": href, **rest} for rel, href, rest in facts.links
                      if rel in ("alternate", "icon", "shortcut icon", "apple-touch-icon")],
        "headings": [{"level": level, "text": heading} for level, heading in facts.headings],
        "links": {
            "internal": [{"path": path, "text": label, "count": count} for (path, label), count in internal.items()],
            "external": [{"href": href, "text": label, "count": count} for (href, label), count in external.items()],
        },
        "structured_data": facts.structured_data,
        "images": images,
        "text_scope": scope,
        "words": len(words_in(text)),
        "body_words": len(facts.words),
        "text_sha256": sha256(text.encode("utf-8")),
    }
    return data, text


def extract(out: Path, origin: str, entries: list[Entry]) -> list[str]:
    """Rebuilds pages/, text/, images.json, index.json and SUMMARY.md from raw/.

    Returns every problem with the snapshot, the ones fetch recorded included.
    """
    log = json.loads((out / "fetch.json").read_text(encoding="utf-8")) if (out / "fetch.json").exists() else {"requests": []}
    problems: list[str] = list(log.get("problems", []))
    fetched = {(item["path"], item["layout"]): item for item in log["requests"]}
    media: dict[str, dict] = {}
    rows = []

    for folder in ("pages", "text"):
        for stale in (out / folder).glob("*"):
            stale.unlink()

    for entry in entries:
        slug = slug_for(entry.path)
        record = {"path": entry.path, "action": entry.action, "layouts": {}}
        for layout in LAYOUTS:
            file = out / "raw" / f"{slug}.{layout}.html.gz"
            if not file.exists():
                problems.append(f"{entry.path} ({layout}): no saved page. Run fetch.")
                continue
            raw_html = gzip.decompress(file.read_bytes()).decode("utf-8", errors="replace")
            data, text = facts_for(raw_html, origin)
            request = fetched.get((entry.path, layout), {})
            data = {"status": request.get("status"), "final_url": request.get("final_url"),
                    "fetched_at": request.get("fetched_at"), "bytes": request.get("bytes"),
                    "raw_file": f"raw/{file.name}", "raw_sha256": request.get("sha256"),
                    "text_file": f"text/{slug}.{layout}.txt", **data}
            (out / "text").mkdir(parents=True, exist_ok=True)
            (out / "text" / f"{slug}.{layout}.txt").write_text(text + "\n", encoding="utf-8")
            record["layouts"][layout] = data

            wanted = origin + (entry.path if entry.path != "/" else "")
            if (data["canonical"] or "").rstrip("/") != wanted.rstrip("/"):
                problems.append(f"{entry.path} ({layout}): canonical is {data['canonical']!r}, expected {wanted}. "
                                "The saved page may not be the real page.")
            if layout == "phone" and "desktop" in record["layouts"]:
                viewport = data["meta"].get("viewport")
                if viewport == record["layouts"]["desktop"]["meta"].get("viewport"):
                    problems.append(f"{entry.path} (phone): the viewport tag is the same as on desktop ({viewport}). "
                                    "The phone layout may not have been served.")
            for found, item in media_in(raw_html).items():
                merged = media.setdefault(found, {**item, "pages": [], "alts": []})
                for key in ("width", "height"):
                    if key in item:
                        merged[key] = item[key]
                merged["names"] = sorted(set(merged.get("names", [])) | set(item.get("names", [])))
                if entry.path not in merged["pages"]:
                    merged["pages"].append(entry.path)
            for image in data["images"]:
                if image["media"] in media and image["alt"] and image["alt"] not in media[image["media"]]["alts"]:
                    media[image["media"]]["alts"].append(image["alt"])
        write_json(out / "pages" / f"{slug}.json", record)
        rows.append(record)

    images = []
    for item in sorted(media.values(), key=lambda value: value["media"]):
        if item["kind"] != "video":
            item["original"] = MEDIA_HOST + item["media"]
        if not item.get("names"):
            item.pop("names", None)
        images.append(item)
    uploads = [item for item in images if item["kind"] == "upload"]
    write_json(out / "images.json", {
        "note": "Every media file the saved pages mention. 'upload' files sit in the owner's own Wix "
                "media account. 'wix-library' files come from Wix's stock library: check the license "
                "before reusing one off Wix.",
        "uploads": len(uploads), "total": len(images), "images": images,
    })

    index = []
    for record in rows:
        row = {"path": record["path"], "action": record["action"]}
        for layout, data in record["layouts"].items():
            row[layout] = {
                "status": data["status"], "title": data["title"], "description": data["description"],
                "canonical": data["canonical"], "h1": [h["text"] for h in data["headings"] if h["level"] == 1],
                "words": data["words"], "images": len(data["images"]),
            }
        index.append(row)
    write_json(out / "index.json", {"origin": origin, "fetched_at": log.get("started_at"), "addresses": index})
    (out / "SUMMARY.md").write_text(summary_markdown(origin, log, index, images, problems, out), encoding="utf-8")
    return problems


def summary_markdown(origin: str, log: dict, index: list[dict], images: list[dict], problems: list[str], out: Path) -> str:
    captured = sum(1 for row in index if all(layout in row and row[layout]["status"] == 200 for layout in LAYOUTS))
    uploads = sum(1 for item in images if item["kind"] == "upload")
    lines = [
        "# Snapshot of the live Wix site",
        "",
        "**Private. Do not commit this folder.** These pages list buyers by name and town.",
        "",
        "This file is written by `scripts/snapshot_site.py`. Do not edit it by hand.",
        "",
        f"- Site: {origin}",
        f"- Fetched: {log.get('started_at') or 'unknown'}",
        f"- Addresses captured in both layouts: {captured} of {len(index)}",
        f"- Photos and graphics the owner uploaded: {uploads} (listed in `images.json`)",
    ]
    sitemap_file = out / "sitemap.json"
    if sitemap_file.exists():
        sitemap = json.loads(sitemap_file.read_text(encoding="utf-8"))
        lines.append(f"- Addresses in the live sitemaps: {len(sitemap['addresses'])}. "
                     f"Not in the legacy list: {len(sitemap['not_in_legacy_list'])}. "
                     f"In the list but not in a sitemap: {len(sitemap['not_in_sitemap'])}.")
    lines += ["", "## Needs attention", ""]
    lines += [f"- {problem}" for problem in problems] or ["Nothing."]
    lines += ["", "## What each address says about itself (desktop layout)", "",
              "| Address | Title | Description | H1 | Words | Images |", "|---|---|---|---|---|---|"]

    def cell(value) -> str:
        return str(value if value is not None else "none").replace("|", "\\|").replace("\n", " ")

    for row in index:
        data = row.get("desktop")
        if not data:
            lines.append(f"| `{row['path']}` | not captured | | | | |")
            continue
        description = data["description"]
        lines.append(f"| `{row['path']}` | {cell(data['title'])} | "
                     f"{cell(str(len(description)) + ' characters' if description else None)} | "
                     f"{cell(' / '.join(data['h1']) if data['h1'] else None)} | {data['words']} | {data['images']} |")

    different = []
    for row in index:
        desktop, phone = row.get("desktop"), row.get("phone")
        if desktop and phone:
            for key in ("title", "description", "canonical", "h1"):
                if desktop[key] != phone[key]:
                    different.append(f"- `{row['path']}`: {key} differs between the layouts.")
            if desktop["words"] and abs(desktop["words"] - phone["words"]) > 0.1 * desktop["words"]:
                different.append(f"- `{row['path']}`: {desktop['words']} words on desktop, {phone['words']} on the phone layout.")
    lines += ["", "## Where the phone layout differs", ""] + (different or ["Nowhere: titles, descriptions, canonicals and H1s match, and word counts are within 10%."])
    return "\n".join(lines) + "\n"


def report_markdown(out: Path) -> str:
    """What a run captured, as counts only: safe to show in a public run summary."""
    if not (out / "fetch.json").exists():
        return "## Snapshot of the live site\n\nNothing was captured.\n"
    log = json.loads((out / "fetch.json").read_text(encoding="utf-8"))
    pages = [item for item in log["requests"] if item["layout"]]
    saved = [item for item in pages if item["file"]]
    addresses = {item["path"] for item in pages}
    complete = sum(1 for path in addresses
                   if all(any(item["path"] == path and item["layout"] == layout and item["file"] for item in pages) for layout in LAYOUTS))
    lines = [
        "## Snapshot of the live site",
        "",
        f"- Site: {log['origin']}",
        f"- Fetched: {log['started_at']}",
        f"- Addresses captured in both layouts: {complete} of {len(addresses)}",
        f"- Pages saved: {len(saved)}, {sum(item['bytes'] for item in saved):,} bytes as sent",
    ]
    problems = list(log.get("problems", []))
    if (out / "sitemap.json").exists():
        sitemap = json.loads((out / "sitemap.json").read_text(encoding="utf-8"))
        lines.append(f"- Addresses in the live sitemaps: {len(sitemap['addresses'])}. "
                     f"Not in the legacy list: {len(sitemap['not_in_legacy_list'])}.")
    if (out / "images.json").exists():
        lines.append(f"- Photos and graphics the owner uploaded: {json.loads((out / 'images.json').read_text(encoding='utf-8'))['uploads']}")
    lines += ["", "The snapshot is in the `wix-snapshot` artifact of this run. It names buyers, so download it, "
              "store it privately and never commit it.", "", "### Needs attention", ""]
    lines += [f"- {problem}" for problem in problems] or ["Nothing."]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# images
# ---------------------------------------------------------------------------

def download_images(out: Path, target: Path, workers: int = 4, getter=get) -> list[str]:
    """Saves every uploaded photo in images.json to the target folder."""
    manifest = json.loads((out / "images.json").read_text(encoding="utf-8"))
    wanted = [item["media"] for item in manifest["images"] if item["kind"] == "upload" and _MEDIA_ID.match(item["media"])]
    target.mkdir(parents=True, exist_ok=True)

    def one(media: str) -> dict:
        file = target / media
        if file.exists() and file.stat().st_size:
            return {"media": media, "bytes": file.stat().st_size, "source": "already saved"}
        answer = getter(MEDIA_HOST + media, timeout=120.0)
        source = "original"
        if answer["status"] != 200 or not answer["body"]:
            # Some files are only served through Wix's resizer. Take the largest it offers.
            answer = getter(f"{MEDIA_HOST}{media}/v1/fit/w_4000,h_4000,q_95/{media}", timeout=120.0)
            source = "resized to fit 4000 px"
        if answer["status"] != 200 or not answer["body"]:
            return {"media": media, "error": answer["error"] or str(answer["status"])}
        file.write_bytes(answer["body"])
        return {"media": media, "bytes": len(answer["body"]), "sha256": sha256(answer["body"]),
                "content_type": answer["content_type"], "source": source}

    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(one, wanted))
    saved = [item for item in results if "error" not in item]
    failed = [item for item in results if "error" in item]
    write_json(target / "downloaded.json", {
        "finished_at": now(), "saved": len(saved), "failed": len(failed),
        "bytes": sum(item["bytes"] for item in saved), "files": results,
    })
    print(f"Saved {len(saved)} of {len(wanted)} files, {sum(item['bytes'] for item in saved):,} bytes, to {target}.")
    return [f"{item['media']}: {item['error']}" for item in failed]


# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("step", choices=("fetch", "extract", "report", "images", "all"))
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="the snapshot folder")
    parser.add_argument("--origin", help="the site to read, if not production_url in _config.yml")
    parser.add_argument("--delay", type=float, default=1.0, help="fetch: seconds to wait between requests")
    parser.add_argument("--to", type=Path, help="images: the folder to save the photos in, outside the repo")
    parser.add_argument("--workers", type=int, default=4, help="images: downloads to run at once")
    parser.add_argument("--root", type=Path, default=ROOT, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)

    if args.step == "report":
        print(report_markdown(args.out))
        return 0

    origin = (args.origin or load_settings(args.root).production_url).rstrip("/")
    entries = load_legacy(args.root)
    problems: list[str] = []

    if args.step in ("fetch", "all"):
        print(f"Fetching {len(entries)} addresses in {len(LAYOUTS)} layouts from {origin}")
        problems = fetch(args.out, origin, entries, delay=args.delay)
    if args.step in ("extract", "all"):
        problems = extract(args.out, origin, entries)  # repeats what fetch recorded
        print(f"Wrote the snapshot to {args.out}")
    if args.step == "images":
        if not args.to:
            parser.error("images needs --to FOLDER")
        problems += download_images(args.out, args.to, workers=args.workers)

    for problem in problems:
        print(f"PROBLEM: {problem}")
    print("Done." if not problems else f"Done, with {len(problems)} problem(s) that need attention.")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
