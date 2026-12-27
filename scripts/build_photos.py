#!/usr/bin/env python3
"""Checks her photos and makes the sized copies that the site publishes.

    python3 scripts/build_photos.py                   check photos/, then write the sized copies
    python3 scripts/build_photos.py check             check photos/ only
    python3 scripts/build_photos.py prepare FILE...   make photos ready to commit, into photos/kittens/
        --into photos/cats                            ... or into another folder of photos/

photos/ holds one copy of each photo, as it was prepared. It is never published.
For each one this script writes copies 480, 960 and 1600 px wide, in WebP and in
JPEG, into assets/photos/, and a list of them, assets/photos/manifest.json. A photo
narrower than a size gets its own width instead: nothing is ever enlarged. The
copies are not committed. scripts/build.sh makes them before every build, and the
build stops if a photo a page uses has none, or has changed since they were made.

A photo is only accepted when it is ready to be public:

  it is a JPEG, at most 2000 px on its long edge and at most 500 KB
  it carries no camera, place or editing data (EXIF, XMP, IPTC, comments)

A photo taken at home can carry the home's coordinates, and this repo is public.
So a photo is prepared BEFORE it is committed, with "prepare". That turns it the
right way up, scales it down to the two limits, removes every piece of such data,
and saves it under a lower-case name. The original file is left alone.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import sys
from pathlib import Path

from PIL import Image, ImageCms, ImageOps

from site_config import ROOT

ORIGINALS = "photos"
COPIES = "assets/photos"
MANIFEST = "manifest.json"
WIDTHS = (480, 960, 1600)
LONG_EDGE = 2000
MAX_BYTES = 500_000
JPEG_QUALITY = 80
WEBP_QUALITY = 78
# What Pillow reports for the data a photo must not carry.
PRIVATE_DATA = {"exif": "camera and place data (EXIF)", "xmp": "editing data (XMP)", "photoshop": "caption data (IPTC)",
                "comment": "a comment", "mp": "a second picture inside the file (MPF)"}
_SUFFIX = re.compile(r"\.jpe?g$", re.IGNORECASE)


def originals(root: Path) -> list[Path]:
    folder = root / ORIGINALS
    return sorted(file for file in folder.rglob("*") if file.is_file() and file.name != "README.md") if folder.is_dir() else []


def photo_problems(file: Path, label: str) -> list[str]:
    """What keeps one photo from being public."""
    if not _SUFFIX.search(file.name):
        return [f"{label}: only .jpg photos are kept in {ORIGINALS}/. Prepare it with scripts/build_photos.py prepare."]
    try:
        with Image.open(file) as image:
            image.load()
            kind, size, info = image.format, image.size, dict(image.info)
            has_exif = len(image.getexif()) > 0
    except Exception as error:  # Pillow raises many kinds of error for a file it cannot read
        return [f"{label}: cannot be read as a picture ({error})."]

    problems = []
    if kind != "JPEG":
        problems.append(f"{label}: is a {kind} file with a .jpg name. Prepare it with scripts/build_photos.py prepare.")
    if max(size) > LONG_EDGE:
        problems.append(f"{label}: is {size[0]} by {size[1]} px. A photo is committed at {LONG_EDGE} px or less on its long edge.")
    if file.stat().st_size > MAX_BYTES:
        problems.append(f"{label}: is {file.stat().st_size // 1000} KB. A photo is committed at {MAX_BYTES // 1000} KB or less.")
    found = [what for key, what in PRIVATE_DATA.items() if info.get(key)]
    if has_exif and PRIVATE_DATA["exif"] not in found:
        found.insert(0, PRIVATE_DATA["exif"])
    if found:
        problems.append(f"{label}: carries {', '.join(found)}. This repo is public: prepare the photo with "
                        "scripts/build_photos.py prepare before it is committed.")
    return problems


def check(root: Path) -> list[str]:
    return [problem for file in originals(root) for problem in photo_problems(file, file.relative_to(root).as_posix())]


def in_srgb(image: Image.Image) -> Image.Image:
    """The picture in the color space every screen assumes, with no profile left to carry."""
    profile = image.info.get("icc_profile")
    image = image.convert("RGB") if image.mode != "RGB" else image
    if profile:
        try:
            image = ImageCms.profileToProfile(image, ImageCms.ImageCmsProfile(io.BytesIO(profile)),
                                              ImageCms.createProfile("sRGB"), outputMode="RGB")
        except ImageCms.PyCMSError:
            pass  # an unreadable profile: the colors are taken as they are
    clean = Image.new("RGB", image.size)
    clean.paste(image)
    return clean


def widths_for(width: int) -> list[int]:
    """The widths a photo is published at: the standard ones that fit, then its own."""
    fitting = [size for size in WIDTHS if size <= width]
    if not fitting or (width not in fitting and width < WIDTHS[-1]):
        fitting.append(width)
    return fitting


def copy_names(name: str, widths: list[int]) -> list[str]:
    stem = _SUFFIX.sub("", name)
    return [f"{stem}-{width}.{kind}" for width in widths for kind in ("webp", "jpg")]


def build(root: Path) -> tuple[list[str], dict]:
    """Writes the sized copies. Returns (problems, manifest)."""
    problems = check(root)
    target = root / COPIES
    manifest_file = target / MANIFEST
    try:
        before = json.loads(manifest_file.read_text(encoding="utf-8")) if manifest_file.is_file() else {}
    except json.JSONDecodeError:
        before = {}
    if problems:
        return problems, before

    manifest: dict[str, dict] = {}
    wanted: set[Path] = set()
    for file in originals(root):
        name = file.relative_to(root / ORIGINALS).as_posix()
        digest = hashlib.sha256(file.read_bytes()).hexdigest()
        entry = before.get(name)
        if entry and entry.get("sha256") == digest and all((target / copy).is_file() for copy in copy_names(name, entry["widths"])):
            manifest[name] = entry  # unchanged since its copies were made
        else:
            with Image.open(file) as opened:
                image = in_srgb(opened)
            widths = widths_for(image.width)
            for width in widths:
                height = round(image.height * width / image.width)
                sized = image if width == image.width else image.resize((width, height), Image.Resampling.LANCZOS, reducing_gap=3.0)
                stem = target / _SUFFIX.sub("", name)
                stem.parent.mkdir(parents=True, exist_ok=True)
                sized.save(f"{stem}-{width}.jpg", "JPEG", quality=JPEG_QUALITY, optimize=True, progressive=True)
                sized.save(f"{stem}-{width}.webp", "WEBP", quality=WEBP_QUALITY, method=4)
            manifest[name] = {"width": image.width, "height": image.height, "widths": widths, "sha256": digest}
        wanted.update(target / copy for copy in copy_names(name, manifest[name]["widths"]))

    # A copy whose photo is gone is removed, so that nothing stale is published.
    if target.is_dir():
        for file in sorted(target.rglob("*"), reverse=True):
            if file.is_file() and file != manifest_file and file not in wanted:
                file.unlink()
            elif file.is_dir() and not any(file.iterdir()):
                file.rmdir()
    target.mkdir(parents=True, exist_ok=True)
    manifest_file.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return [], manifest


def public_name(name: str) -> str:
    """A file name in lower case letters, digits and dashes, ending in .jpg."""
    stem = re.sub(r"[^a-z0-9]+", "-", Path(name).stem.lower()).strip("-") or "photo"
    return f"{stem}.jpg"


def prepare(source: Path, folder: Path) -> Path:
    """Writes a copy of one photo that is ready to be committed, and returns it."""
    with Image.open(source) as opened:
        opened.load()
        image = in_srgb(ImageOps.exif_transpose(opened))
    if max(image.size) > LONG_EDGE:
        scale = LONG_EDGE / max(image.size)
        image = image.resize((round(image.width * scale), round(image.height * scale)), Image.Resampling.LANCZOS, reducing_gap=3.0)
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / public_name(source.name)
    for quality in (90, 86, 82, 78):
        image.save(target, "JPEG", quality=quality, optimize=True, progressive=True)
        if target.stat().st_size <= MAX_BYTES:
            return target
    # A photo with this much fine detail is scaled down, a step at a time, until it fits.
    while target.stat().st_size > MAX_BYTES and max(image.size) > 800:
        image = image.resize((round(image.width * 0.88), round(image.height * 0.88)), Image.Resampling.LANCZOS, reducing_gap=3.0)
        image.save(target, "JPEG", quality=78, optimize=True, progressive=True)
    return target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", nargs="?", default="build", choices=("build", "check", "prepare"))
    parser.add_argument("files", nargs="*", type=Path, help="for prepare: the photos as she sent them")
    parser.add_argument("--into", type=Path, help=f"for prepare: the folder inside {ORIGINALS}/ (default {ORIGINALS}/kittens)")
    parser.add_argument("--root", type=Path, default=ROOT, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    root = args.root.resolve()

    if args.action == "prepare":
        if not args.files:
            parser.error("prepare needs at least one photo")
        folder = (args.into or root / ORIGINALS / "kittens").resolve()
        if root / ORIGINALS not in [folder, *folder.parents]:
            parser.error(f"--into must be a folder inside {ORIGINALS}/")
        status = 0
        for source in args.files:
            target = prepare(source, folder)
            left = photo_problems(target, target.relative_to(root).as_posix())
            for problem in left:
                print(problem)
            if left:
                status = 1
            else:
                with Image.open(target) as image:
                    print(f"{target.relative_to(root).as_posix()}: ready, {image.width} by {image.height} px, {target.stat().st_size // 1000} KB")
        return status

    if args.action == "check":
        problems = check(root)
        count = len(originals(root))
    else:
        problems, manifest = build(root)
        count = len(originals(root))
    for problem in problems:
        print(problem)
    if problems:
        print(f"Photos: {len(problems)} problem{'' if len(problems) == 1 else 's'} in {count} photo{'' if count == 1 else 's'}. No sized copy was written.")
        return 1
    if args.action == "check":
        print(f"Photos: {count} checked, all ready to be public.")
    else:
        copies = sum(len(entry["widths"]) * 2 for entry in manifest.values())
        print(f"Photos: {count} checked, {copies} sized copies in {COPIES}/.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
