"""scripts/build_photos.py: which photos may be public, how one is prepared, and the sized copies."""

from __future__ import annotations

import io
import json
import random
from pathlib import Path

import pytest
from PIL import ExifTags, Image, ImageCms

import build_photos
from build_photos import build, check, photo_problems, prepare, public_name, widths_for
from conftest import ROOT, add_photo


def from_a_phone(file: Path, size=(4000, 3000), orientation=6) -> Path:
    """A photo as a phone saves it: turned by a tag, with the camera and the place written into it."""
    exif = Image.Exif()
    exif[ExifTags.Base.Make] = "A phone maker"
    exif[ExifTags.Base.Model] = "A phone"
    exif[ExifTags.Base.Orientation] = orientation
    exif[ExifTags.Base.DateTime] = "2026:12:24 09:30:00"
    place = exif.get_ifd(ExifTags.IFD.GPSInfo)
    place[ExifTags.GPS.GPSLatitudeRef] = "N"
    place[ExifTags.GPS.GPSLatitude] = (35.0, 43.0, 57.0)
    place[ExifTags.GPS.GPSLongitudeRef] = "W"
    place[ExifTags.GPS.GPSLongitude] = (78.0, 51.0, 1.0)
    file.parent.mkdir(parents=True, exist_ok=True)
    Image.linear_gradient("L").resize(size).convert("RGB").save(file, "JPEG", quality=85, exif=exif)
    return file


def noisy(file: Path, size=(2000, 1500), quality=95) -> Path:
    """A photo full of fine detail, which makes a heavy file."""
    file.parent.mkdir(parents=True, exist_ok=True)
    generator = random.Random(7)
    small = Image.frombytes("RGB", (size[0] // 2, size[1] // 2), generator.randbytes(size[0] * size[1] * 3 // 4))
    small.resize(size, Image.Resampling.NEAREST).save(file, "JPEG", quality=quality)
    return file


# Which photos may be public

def test_a_prepared_photo_is_accepted(tmp_path):
    add_photo(tmp_path, "kittens/orion-1.jpg", size=(2000, 1500))
    assert check(tmp_path) == []


def test_the_phone_photo_of_these_tests_really_carries_a_place(tmp_path):
    with Image.open(from_a_phone(tmp_path / "photo.jpg")) as image:
        exif = image.getexif()
        assert exif[ExifTags.Base.Model] == "A phone"
        assert exif.get_ifd(ExifTags.IFD.GPSInfo)[ExifTags.GPS.GPSLatitudeRef] == "N"


def test_a_photo_with_camera_or_place_data_is_refused(tmp_path):
    from_a_phone(tmp_path / "photos" / "kittens" / "orion-1.jpg", size=(1600, 1200))
    assert check(tmp_path) == [
        "photos/kittens/orion-1.jpg: carries camera and place data (EXIF). This repo is public: prepare the photo with "
        "scripts/build_photos.py prepare before it is committed."]


def test_a_comment_inside_a_photo_is_refused(tmp_path):
    add_photo(tmp_path, "kittens/orion-1.jpg", comment=b"Taken in the nursery at home")
    assert "carries a comment." in check(tmp_path)[0]


def test_a_photo_that_is_too_large_or_too_heavy_is_refused(tmp_path):
    add_photo(tmp_path, "kittens/wide.jpg", size=(2400, 1800))
    noisy(tmp_path / "photos" / "kittens" / "heavy.jpg")
    heavy, wide = check(tmp_path)
    assert wide == "photos/kittens/wide.jpg: is 2400 by 1800 px. A photo is committed at 2000 px or less on its long edge."
    assert heavy.startswith("photos/kittens/heavy.jpg: is ") and heavy.endswith(" KB. A photo is committed at 500 KB or less.")


def test_only_jpeg_photos_are_kept(tmp_path):
    folder = tmp_path / "photos" / "kittens"
    folder.mkdir(parents=True)
    Image.new("RGB", (800, 600), "white").save(folder / "orion-1.png")
    Image.new("RGB", (800, 600), "white").save(folder / "orion-2.jpg", "PNG")
    (folder / "orion-3.jpg").write_bytes(b"not a picture")
    first, second, third = check(tmp_path)
    assert first == "photos/kittens/orion-1.png: only .jpg photos are kept in photos/. Prepare it with scripts/build_photos.py prepare."
    assert second == "photos/kittens/orion-2.jpg: is a PNG file with a .jpg name. Prepare it with scripts/build_photos.py prepare."
    assert third.startswith("photos/kittens/orion-3.jpg: cannot be read as a picture")


def test_the_readme_in_the_folder_is_not_a_photo(tmp_path):
    (tmp_path / "photos").mkdir()
    (tmp_path / "photos" / "README.md").write_text("# Photos\n", encoding="utf-8")
    assert check(tmp_path) == [] and build(tmp_path) == ([], {})


def test_the_photos_in_the_repo_are_ready_to_be_public():
    assert check(ROOT) == []


# Preparing a photo

def test_prepare_turns_a_phone_photo_into_one_that_may_be_public(tmp_path):
    sent = from_a_phone(tmp_path / "sent" / "IMG_4031 (1).JPEG")
    before = sent.read_bytes()
    target = prepare(sent, tmp_path / "photos" / "kittens")
    assert target == tmp_path / "photos" / "kittens" / "img-4031-1.jpg"
    assert sent.read_bytes() == before, "the photo as it was sent is left alone"
    with Image.open(target) as image:
        assert image.format == "JPEG"
        assert image.size == (1500, 2000), "turned the right way up, then scaled to 2000 px on the long edge"
        assert len(image.getexif()) == 0 and "exif" not in image.info and "icc_profile" not in image.info
    assert target.stat().st_size <= build_photos.MAX_BYTES
    assert photo_problems(target, "it") == []


def test_prepare_brings_a_heavy_photo_under_the_weight_limit(tmp_path):
    sent = noisy(tmp_path / "sent" / "detail.jpg", size=(2000, 1500), quality=98)
    assert sent.stat().st_size > build_photos.MAX_BYTES
    target = prepare(sent, tmp_path / "photos" / "kittens")
    assert target.stat().st_size <= build_photos.MAX_BYTES
    assert photo_problems(target, "it") == []


def test_prepare_keeps_a_small_photo_at_its_size(tmp_path):
    sent = add_photo(tmp_path / "sent", "Small Photo.jpg", size=(900, 600))
    with Image.open(prepare(sent, tmp_path / "photos" / "kittens")) as image:
        assert image.size == (900, 600)


@pytest.mark.parametrize("sent, stored", [("IMG_4031.JPEG", "img-4031.jpg"), ("Orion at 8 weeks.jpg", "orion-at-8-weeks.jpg"),
                                          ("Kätzchen №1.png", "k-tzchen-1.jpg"), ("....jpg", "photo.jpg")])
def test_a_prepared_photo_gets_a_name_the_data_file_accepts(sent, stored):
    assert public_name(sent) == stored


# The sized copies

def test_a_photo_is_published_in_three_widths_and_two_formats(tmp_path):
    add_photo(tmp_path, "kittens/orion-1.jpg", size=(1800, 1350))
    problems, manifest = build(tmp_path)
    assert problems == []
    entry = manifest["kittens/orion-1.jpg"]
    assert (entry["width"], entry["height"], entry["widths"]) == (1800, 1350, [480, 960, 1600])
    assert len(entry["sha256"]) == 64
    copies = tmp_path / "assets" / "photos" / "kittens"
    assert sorted(file.name for file in copies.iterdir()) == sorted(
        f"orion-1-{width}.{kind}" for width in (480, 960, 1600) for kind in ("jpg", "webp"))
    for width, height in ((480, 360), (960, 720), (1600, 1200)):
        for kind, wanted in (("jpg", "JPEG"), ("webp", "WEBP")):
            with Image.open(copies / f"orion-1-{width}.{kind}") as image:
                assert (image.format, image.size) == (wanted, (width, height))
    assert json.loads((tmp_path / "assets" / "photos" / "manifest.json").read_text(encoding="utf-8")) == manifest
    assert (copies / "orion-1-480.webp").stat().st_size < (copies / "orion-1-1600.webp").stat().st_size


@pytest.mark.parametrize("width, widths", [(2000, [480, 960, 1600]), (1600, [480, 960, 1600]), (1200, [480, 960, 1200]),
                                           (960, [480, 960]), (700, [480, 700]), (300, [300])])
def test_nothing_is_ever_enlarged(width, widths):
    assert widths_for(width) == widths


def test_a_narrow_photo_gets_its_own_width_as_the_largest_copy(tmp_path):
    add_photo(tmp_path, "kittens/orion-1.jpg", size=(1200, 900))
    _, manifest = build(tmp_path)
    assert manifest["kittens/orion-1.jpg"]["widths"] == [480, 960, 1200]
    with Image.open(tmp_path / "assets" / "photos" / "kittens" / "orion-1-1200.jpg") as image:
        assert image.size == (1200, 900)


def test_a_copy_carries_no_color_profile_and_no_data(tmp_path):
    file = tmp_path / "photos" / "kittens" / "orion-1.jpg"
    file.parent.mkdir(parents=True)
    profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    Image.linear_gradient("L").resize((1000, 750)).convert("RGB").save(file, "JPEG", icc_profile=profile)
    assert check(tmp_path) == [], "a color profile is not private"
    build(tmp_path)
    for copy in (tmp_path / "assets" / "photos" / "kittens").iterdir():
        with Image.open(copy) as image:
            assert "icc_profile" not in image.info and len(image.getexif()) == 0, copy.name


def test_copies_are_only_made_again_when_the_photo_changes(tmp_path):
    add_photo(tmp_path, "kittens/orion-1.jpg")
    add_photo(tmp_path, "kittens/nissa-1.jpg")
    build(tmp_path)
    copies = tmp_path / "assets" / "photos" / "kittens"
    stamps = {file.name: file.stat().st_mtime_ns for file in copies.iterdir()}

    add_photo(tmp_path, "kittens/orion-1.jpg", size=(1000, 750))
    _, manifest = build(tmp_path)
    assert manifest["kittens/orion-1.jpg"]["widths"] == [480, 960, 1000]
    after = {file.name: file.stat().st_mtime_ns for file in copies.iterdir()}
    assert all(after[name] == stamp for name, stamp in stamps.items() if name.startswith("nissa-1-")), "untouched"
    assert after["orion-1-480.jpg"] != stamps["orion-1-480.jpg"]
    assert "orion-1-1600.jpg" not in after and "orion-1-1000.jpg" in after, "the copy at a width the new photo lacks is removed"


def test_the_copies_of_a_removed_photo_are_removed(tmp_path):
    add_photo(tmp_path, "kittens/orion-1.jpg")
    gone = add_photo(tmp_path, "cats/queen-1.jpg")
    build(tmp_path)
    assert (tmp_path / "assets" / "photos" / "cats" / "queen-1-480.webp").is_file()
    gone.unlink()
    _, manifest = build(tmp_path)
    assert list(manifest) == ["kittens/orion-1.jpg"]
    assert not (tmp_path / "assets" / "photos" / "cats").exists()
    assert (tmp_path / "assets" / "photos" / "kittens" / "orion-1-480.webp").is_file()


def test_one_photo_that_is_not_ready_stops_the_step_before_anything_is_written(tmp_path):
    add_photo(tmp_path, "kittens/orion-1.jpg")
    from_a_phone(tmp_path / "photos" / "kittens" / "nissa-1.jpg", size=(1600, 1200))
    problems, manifest = build(tmp_path)
    assert len(problems) == 1 and manifest == {}
    assert not (tmp_path / "assets" / "photos").exists()


# Command line

def test_command_line(tmp_path, capsys):
    add_photo(tmp_path, "kittens/orion-1.jpg")
    assert build_photos.main(["--root", str(tmp_path)]) == 0
    assert "Photos: 1 checked, 6 sized copies in assets/photos/." in capsys.readouterr().out
    assert build_photos.main(["check", "--root", str(tmp_path)]) == 0
    assert "Photos: 1 checked, all ready to be public." in capsys.readouterr().out

    sent = from_a_phone(tmp_path / "sent" / "IMG_0007.jpg")
    assert build_photos.main(["prepare", str(sent), "--root", str(tmp_path)]) == 0
    assert "photos/kittens/img-0007.jpg: ready, 1500 by 2000 px," in capsys.readouterr().out
    assert build_photos.main(["prepare", str(sent), "--into", str(tmp_path / "photos" / "cats"), "--root", str(tmp_path)]) == 0
    assert (tmp_path / "photos" / "cats" / "img-0007.jpg").is_file()

    from_a_phone(tmp_path / "photos" / "kittens" / "raw.jpg", size=(1600, 1200))
    assert build_photos.main(["--root", str(tmp_path)]) == 1
    printed = capsys.readouterr().out
    assert "photos/kittens/raw.jpg: carries camera and place data (EXIF)." in printed
    assert "Photos: 1 problem in 4 photos. No sized copy was written." in printed


def test_prepare_only_writes_inside_the_photo_folder(tmp_path):
    sent = add_photo(tmp_path / "sent", "a.jpg")
    with pytest.raises(SystemExit):
        build_photos.main(["prepare", str(sent), "--into", str(tmp_path / "elsewhere"), "--root", str(tmp_path)])
    assert not (tmp_path / "elsewhere").exists()
