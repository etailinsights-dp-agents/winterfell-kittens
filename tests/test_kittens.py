"""The kitten and litter records, the rules the build holds them to, and the two pages printed from them."""

from __future__ import annotations

import datetime
import re
from pathlib import Path

import pytest
import yaml

import check_privacy
from check_parity import check_parity
from check_urls import check_built
from conftest import (ROOT, add_photo, build, change_record, edit_front_matter, edit_yaml, fails_with, give_photos,
                      kittens_here, kittens_without_photo, output)
from page_facts import read_page
from site_config import load_legacy, load_settings

DATA = ROOT / "_data"
KITTENS = yaml.safe_load((DATA / "kittens.yml").read_text(encoding="utf-8"))
LITTERS = yaml.safe_load((DATA / "litters.yml").read_text(encoding="utf-8"))
FACTS = yaml.safe_load((DATA / "site.yml").read_text(encoding="utf-8"))
STATUSES = yaml.safe_load((DATA / "statuses.yml").read_text(encoding="utf-8"))
HERE = [kitten for kitten in KITTENS if kitten["status"] != "placed"]
HOME = [kitten for kitten in KITTENS if kitten["status"] == "placed"]
BORN = {litter["id"]: litter.get("born") for litter in LITTERS}


def section(html: str, heading_id: str) -> str:
    """The part of a page under the heading with this id, up to the end of its section."""
    start = html.index(f'aria-labelledby="{heading_id}"')
    return html[start:html.index("</section>", start)]


def cards(html: str) -> list[str]:
    return re.findall(r'<article class="card[^"]*" id="[^"]+">.*?</article>', html, flags=re.DOTALL)


def names(html: str, level: int = 3) -> list[str]:
    return [re.sub(r"\s+", " ", name).strip() for name in re.findall(rf"<h{level}>(.*?)</h{level}>", html, flags=re.DOTALL)]


def shown(name: str) -> str:
    """A name as the page prints it."""
    return name.replace("&", "&amp;").replace('"', "&quot;").replace("'", "&#39;")


def long_date(day: datetime.date) -> str:
    return f"{day:%B} {day.day}, {day.year}"


@pytest.fixture(scope="module")
def available(preview_site) -> str:
    return (preview_site / "availablekittens.html").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def gallery(preview_site) -> str:
    return (preview_site / "kittens.html").read_text(encoding="utf-8")


# The records in the repo

def test_the_seed_holds_what_the_wix_page_lists():
    assert len(KITTENS) == 115 and len(LITTERS) == 31
    assert [kitten["name"] for kitten in KITTENS if kitten["status"] == "available"] == ["Orion", "Nissa Nissa"]
    assert len(HERE) == 17 and len(HOME) == 98
    assert {kitten["status"] for kitten in HERE} == {"available", "reserved"}
    assert sum(1 for litter in LITTERS if litter.get("placed")) == 1, "litter E.2: three kittens, none listed by name"


def test_the_kittens_still_here_are_the_ones_the_wix_kittens_page_lists():
    baseline = yaml.safe_load((ROOT / "site-backup" / "baseline" / "kittens.yml").read_text(encoding="utf-8"))
    listed = [line for line in baseline["text"].splitlines()[1:-2:3]]
    assert len(listed) == 18 and listed[0] == "Valentina"
    assert sorted(kitten["name"] for kitten in HERE) == sorted(listed[1:]), "Valentina waits for the owner (see the page's confirm)"


def test_no_record_holds_a_field_for_a_person():
    allowed = {"name", "litter", "sex", "color", "status", "go_home_on", "photos", "note", "pedigree_url", "confirm"}
    assert {key for kitten in KITTENS for key in kitten} <= allowed
    for file in ("kittens.yml", "litters.yml", "site.yml"):
        assert check_privacy.buyer_lines((DATA / file).read_text(encoding="utf-8")) == [], file


def test_a_name_may_repeat_across_litters_but_not_within_one():
    keys = [(kitten["litter"], kitten["name"]) for kitten in KITTENS]
    assert len(set(keys)) == len(keys)
    assert sum(1 for kitten in KITTENS if kitten["name"] == "Naerys Targaryen") == 2, "litter N of 2025 and litter N.2 of 2026"


def test_every_go_home_date_on_record_respects_the_go_home_age():
    for kitten in KITTENS:
        if "go_home_on" in kitten:
            assert kitten["go_home_on"] >= BORN[kitten["litter"]] + datetime.timedelta(weeks=FACTS["go_home_age_weeks"]), kitten["name"]
    assert all("go_home_on" in kitten for kitten in HERE), "each pickup date on the Wix page is later than the earliest one"


# Rules the build enforces

def kitten(name: str, change):
    return lambda source: change_record(source, "kittens.yml", "name", name, change)


def litter(litter_id: str, change):
    return lambda source: change_record(source, "litters.yml", "id", litter_id, change)


def facts(change):
    return lambda source: edit_yaml(source / "_data" / "site.yml", change)


def add_kitten(**fields):
    record = {"name": "Olyvar", "litter": "N.2", "sex": "male", "color": "Blue", "status": "placed", **fields}
    return lambda source: edit_yaml(source / "_data" / "kittens.yml", lambda kittens: kittens.insert(0, record))


def add_litter(**fields):
    return lambda source: edit_yaml(source / "_data" / "litters.yml", lambda litters: litters.insert(0, fields))


RULES = {
    "kitten-no-name": (kitten("Orion", lambda record: record.pop("name")), "_data/kittens.yml: kitten 1 has no name."),
    "kitten-unknown-litter": (kitten("Orion", lambda record: record.update(litter="Q.9")),
                              '_data/kittens.yml: Orion: the litter "Q.9" is not in _data/litters.yml.'),
    "kitten-sex": (kitten("Orion", lambda record: record.update(sex="boy")),
                   '_data/kittens.yml: Orion (born-2026-07-07): sex must be male or female. It is "boy".'),
    "kitten-no-color": (kitten("Orion", lambda record: record.pop("color")), "_data/kittens.yml: Orion (born-2026-07-07) has no color."),
    "kitten-unknown-status": (kitten("Orion", lambda record: record.update(status="sold")),
                              'the status "sold" is unknown. Use one of: available, waitlist_only, awaiting_deposit, reserved, on_hold, placed.'),
    "kitten-twice": (add_kitten(name="Nissa Nissa"), "_data/kittens.yml: Nissa Nissa (N.2) is listed twice."),
    "kitten-unknown-field": (kitten("Orion", lambda record: record.update(colour="Blue")),
                             "_data/kittens.yml: Orion (born-2026-07-07) has an unknown field, colour. The fields are: name, litter,"),
    "kitten-buyer-field": (kitten("Orion", lambda record: record.update(reserved_by="A family")),
                           "has a field named reserved_by. This repo is public: no buyer's or family's name, town or contact is ever stored."),
    "kitten-town-field": (kitten("Orion", lambda record: record.update(town="Somewhere")), "has a field named town. This repo is public"),
    "go-home-too-early": (kitten("Nissa Nissa", lambda record: record.update(go_home_on=datetime.date(2027, 1, 21))),
                          "Nissa Nissa (N.2): go_home_on is 2027-01-21, under 12 weeks after the birth on 2026-10-30. The earliest is 2027-01-22."),
    "go-home-not-a-date": (kitten("Orion", lambda record: record.update(go_home_on="Christmas Eve")),
                           'go_home_on must be a date written as YEAR-MONTH-DAY. It is "Christmas Eve".'),
    "photo-missing": (kitten("Orion", lambda record: record.update(photos=["kittens/orion-1.jpg"])),
                      "Orion (born-2026-07-07): the photo photos/kittens/orion-1.jpg does not exist."),
    "photo-name": (kitten("Orion", lambda record: record.update(photos=["kittens/IMG_4031.JPG"])),
                   'the photo "kittens/IMG_4031.JPG" must be a .jpg in photos/, named in lower case letters, digits and dashes'),
    "photos-not-a-list": (kitten("Orion", lambda record: record.update(photos="kittens/orion-1.jpg")), "photos must be a list of files in photos/."),
    "pedigree-not-a-link": (kitten("Orion", lambda record: record.update(pedigree_url="pawpeds.com/orion")),
                            'pedigree_url must be a full https address. It is "pawpeds.com/orion".'),
    "note-not-text": (kitten("Orion", lambda record: record.update(note=["Blue collar"])), "Orion (born-2026-07-07): note must be text."),
    "kitten-of-an-unborn-litter": (lambda source: (add_litter(id="P.2", expected="2027-03")(source), add_kitten(litter="P.2")(source)),
                                   "Olyvar (P.2): litter P.2 is not born yet, so it cannot have kittens."),
    "kitten-of-a-closed-litter": (add_kitten(litter="E.2"), "Olyvar (E.2): litter E.2 is marked placed with no kitten listed by name"),
    "litter-no-id": (litter("N.2", lambda record: record.pop("id")), "_data/litters.yml: litter 1 needs an id made of letters, digits, dots and dashes"),
    "litter-twice": (add_litter(id="N.2", born=datetime.date(2026, 10, 30)), "_data/litters.yml: litter N.2 is listed twice."),
    "litter-born-and-expected": (litter("N.2", lambda record: record.update(expected="2026-10")), "litter N.2 needs born or expected, and not both."),
    "litter-neither": (add_litter(id="P.2"), "litter P.2 needs born or expected, and not both."),
    "litter-born-not-a-date": (add_litter(id="P.2", born="October 30"), 'litter P.2: born must be a date written as YEAR-MONTH-DAY. It is "October 30".'),
    "litter-born-in-the-future": (add_litter(id="P.2", born=datetime.date(2999, 1, 1)),
                                  "litter P.2: born is 2999-01-01, which is in the future. A litter that is not born yet uses expected."),
    "litter-expected-format": (add_litter(id="P.2", expected="March 2027"), 'expected must be a month written as "YEAR-MONTH", such as "2027-03". It is "March 2027".'),
    "litter-flag": (litter("N.2", lambda record: record.update(lettered="no")), 'litter N.2: lettered must be true or false. It is "no".'),
    "litter-placed-unborn": (add_litter(id="P.2", expected="2027-03", placed=True), "litter P.2 is marked placed, but it is not born yet."),
    "litter-parent-without-cat-records": (litter("N.2", lambda record: record.update(queen="sample-queen")),
                                          "litter N.2 names its queen, but there are no cat records yet (_data/cats.yml)."),
    "litter-unknown-field": (litter("N.2", lambda record: record.update(letter="N")), "litter N.2 has an unknown field, letter."),
    "facts-go-home-age": (facts(lambda data: data.update(go_home_age_weeks=10, go_home_age_latest_weeks=14)),
                          "_data/site.yml: go_home_age_weeks is 10. No kitten goes home before 12 weeks."),
    "facts-ages-in-order": (facts(lambda data: data.update(go_home_age_latest_weeks=11)), "go_home_age_latest_weeks (11) is under go_home_age_weeks (12)."),
    "facts-not-a-number": (facts(lambda data: data.update(selection_age_weeks="about 6")), 'selection_age_weeks must be a whole number of weeks. It is "about 6".'),
    "facts-earlier-listings": (facts(lambda data: data.update(earlier_listings="archive")), 'earlier_listings must be available_kittens or gallery. It is "archive".'),
    "facts-unknown-field": (facts(lambda data: data.update(deposit=600)), "_data/site.yml: the file has an unknown field, deposit."),
    "facts-confirm-without-a-question": (facts(lambda data: data["confirm"].update(price=None)), "_data/site.yml: confirm lists price without saying what is to be confirmed."),
}


@pytest.mark.parametrize("name", RULES)
def test_a_record_that_breaks_a_rule_stops_the_build(scratch, tmp_path, name):
    change, message = RULES[name]
    change(scratch)
    text = fails_with(scratch, tmp_path, message)
    assert "Data:" in text, "the stop is reported under Data"


def test_a_missing_data_file_stops_the_build(scratch, tmp_path):
    (scratch / "_data" / "site.yml").unlink()
    fails_with(scratch, tmp_path, "_data/site.yml is missing or is not a set of named facts.")
    (scratch / "_data" / "litters.yml").write_text("just words\n", encoding="utf-8")
    text = fails_with(scratch, tmp_path, "_data/litters.yml is missing or is not a list of litters.")
    assert "_data/kittens.yml" not in text, "one message, not one for every kitten whose litter is now unknown"


def test_every_broken_record_is_reported_in_one_run(scratch, tmp_path):
    kitten("Orion", lambda record: record.update(sex="boy", status="sold"))(scratch)
    litter("N.2", lambda record: record.update(lettered="no"))(scratch)
    text = fails_with(scratch, tmp_path, "sex must be male or female", 'the status "sold" is unknown', "lettered must be true or false",
                      "The site was not built (3 problems).")
    assert "Launch blocker" not in text, "a broken record is a mistake to fix, not an open question"


def test_a_page_lists_its_open_questions_with_their_text(scratch, tmp_path):
    edit_front_matter(scratch / "pages" / "kittens.html", lambda front: front.update(confirm={"valentina": None}))
    fails_with(scratch, tmp_path, "pages/kittens.html: confirm lists valentina without saying what is to be confirmed.")


def test_a_status_line_from_wix_in_a_note_is_caught_by_the_privacy_check(scratch):
    # Put together from parts, so that this file never holds such a line itself. The name is made up.
    made_up = "Reserved" + " - " + "Jordan P - Cary, NC"
    kitten("Orion", lambda record: record.update(note=made_up))(scratch)
    problems = check_privacy.check([scratch / "_data" / "kittens.yml"], scratch)
    assert len(problems) == 1 and problems[0].startswith("_data/kittens.yml: a buyer is named on line ")


# The lists behind the pages

def test_the_build_reports_what_it_read(scratch, tmp_path):
    process = build(scratch, tmp_path / "out", staging=True)
    assert "Data: 115 kittens in 31 litters. 2 available, 17 still here without a photo." in output(process)


def test_a_question_on_a_record_blocks_the_launch_until_it_is_removed(scratch, tmp_path):
    text = fails_with(scratch, tmp_path, "Unconfirmed in _data/kittens.yml: Laima.", "Unconfirmed in _data/litters.yml: E.2.",
                      "Unconfirmed in _data/site.yml: litter_letters.", "Unconfirmed on /kittens: valentina.",
                      "Unconfirmed on /availablekittens: description.", staging=False)
    assert "Photo to come: 17 for kittens still here (Orion, Nissa Nissa, Laima," in text
    kitten("Laima", lambda record: record.pop("confirm"))(scratch)
    assert "Unconfirmed in _data/kittens.yml: Laima." not in fails_with(scratch, tmp_path, "Unconfirmed in _data/litters.yml: E.2.", staging=False)


# Available Kittens

def test_available_kittens_carries_the_wix_title_and_one_top_heading(available):
    page = read_page(available)
    assert page.title == "Available Kittens | Winterfellcats"
    assert page.canonical == "https://www.winterfellsiberiankittens.com/availablekittens"
    assert page.headings_at(1) == ["Available kittens"]
    assert page.headings_at(2) == ["Available now", "How reservations work", "Upcoming litters", "Reserved kittens",
                                   "Earlier litters", "Good to know"], "what can be reserved comes first"
    assert page.structured_data == []


def test_available_kittens_come_first_each_with_a_way_to_apply(available):
    first = section(available, "available-now")
    assert names(first) == ["Orion", "Nissa Nissa"], "in the order of the data file"
    for card in cards(first):
        assert '<span class="status status--available">Available</span>' in card
        assert re.search(r'<a class="button" href="/winterfell-kittens/adoptionapplication#apply">Apply for [^<]+</a>', card)
    orion = cards(first)[0]
    assert "<li>Blue with White, male</li>" in orion
    assert 'Born <time datetime="2026-07-07">July 7, 2026</time><span data-born="2026-07-07"></span>' in orion
    assert 'Goes home around <time datetime="2026-12-24">December 24, 2026</time>' in orion
    assert '<p class="card__note">Neutered, all vaccines and microchipped.</p>' in orion
    assert "<li>Litter N.2</li>" in cards(first)[1] and "Litter" not in orion, "Orion has no litter letter"


def test_reserved_kittens_show_the_word_reserved_and_nothing_about_a_buyer(available):
    reserved = section(available, "reserved")
    assert names(reserved) == [kitten["name"] for kitten in HERE if kitten["status"] == "reserved"]
    for card in cards(reserved):
        assert card.count('<span class="status status--reserved">Reserved</span>') == 1
        assert "Apply for" not in card, "only an available kitten offers the application"
    text = read_page(available).main_text
    assert check_privacy.buyer_lines(text) == []
    assert not re.search(r", [A-Z]{2}\b", text), "no town and state anywhere on the page"
    megan = next(card for card in cards(reserved) if "<h3>Megan</h3>" in card)
    assert megan.count('class="card__note"') == 4, "her three note paragraphs and the collaboration line"
    assert "Winterfell international breeder collaboration." in megan


def test_a_kitten_without_its_own_date_goes_home_at_the_go_home_age(scratch, tmp_path):
    kitten("Nissa Nissa", lambda record: record.pop("go_home_on"))(scratch)
    process = build(scratch, tmp_path / "out", staging=True)
    assert process.returncode == 0, output(process)
    html = (tmp_path / "out" / "availablekittens.html").read_text(encoding="utf-8")
    assert 'Goes home around <time datetime="2027-01-22">January 22, 2027</time>' in cards(section(html, "available-now"))[1]


def test_earlier_listings_stay_on_the_page_collapsed_by_litter(available):
    earlier = section(available, "earlier")
    litters = re.findall(r'<details class="litter" id="([^"]+)">', earlier)
    assert "<details class=\"litter\" open" not in earlier and " open>" not in earlier, "every litter starts closed"
    assert litters[:4] == ["litter-m-2", "litter-l-2", "litter-j-2", "litter-born-2026-06-10"], "newest first"
    assert litters[-2:] == ["litter-o", "litter-n"]
    assert len(litters) == len({kitten["litter"] for kitten in HOME}) + 1, "each litter with a kitten at home, and litter E.2"
    assert names(earlier)[:4] == ["Litter M.2", "Litter L.2", "Litter J.2", "Born June 10, 2026"]
    for kitten in HOME:
        assert f"<strong>{shown(kitten['name'])}</strong>" in earlier, kitten["name"]
    assert 'Born <time datetime="2026-09-24">September 24, 2026</time>, 3 kittens' in earlier
    assert earlier.count("data-photo-placeholder") == 0 and "status--" not in earlier, "a kitten that is home shows no slot and no status"
    assert '<a href="https://www.pawpeds.com/db/?a=p&amp;ids=3:1787169;2:1714038&amp;g=4&amp;p=sib&amp;o=elastic">Pedigree of Nergal</a>' in earlier


def test_a_litter_with_no_kitten_by_name_keeps_its_note(available):
    start = available.index('<details class="litter" id="litter-e-2">')
    block = available[start:available.index("</details>", start)]
    assert "<h3>Litter E.2</h3>" in block and "February 6, 2026" in block
    assert "<p>3 kittens: 1 Smoke (Female), 1 Bimetallic Silver + Gold (Male), 1 Blue Silver with Blue Eyes (Male).</p>" in block
    assert "This litter was produced in collaboration with another breeder." in block
    assert "litter__kittens" not in block


def test_every_kitten_is_on_available_kittens_exactly_once(available):
    for kitten in KITTENS:
        if kitten["name"] != "Naerys Targaryen":
            assert len(re.findall(rf">{re.escape(shown(kitten['name']))}</(?:h3|strong)>", available)) == 1, kitten["name"]
    assert available.count(">Naerys Targaryen</") == 2
    anchors = re.findall(r'<(?:article class="card[^"]*"|li) id="([^"]+)"', available)
    assert len(anchors) == len(set(anchors)) == 115, "each kitten can be linked to"
    assert "naerys-targaryen-n-2" in anchors and "naerys-targaryen-n" in anchors


def test_the_key_to_the_labels_is_printed_from_the_statuses(available):
    key = section(available, "reservations")
    for name, status in STATUSES.items():
        assert f'<span class="status status--{name.replace("_", "-")}">{status["label"]}</span>' in key
        assert f"<dd>{shown(status['meaning'])}</dd>" in key
    assert f"around {FACTS['selection_age_weeks']} weeks of age" in key
    assert f"between {FACTS['go_home_age_weeks']} and {FACTS['go_home_age_latest_weeks']} weeks of age" in key


def test_upcoming_litters_prints_her_note_and_announces_litters_from_the_records(available, scratch, tmp_path):
    upcoming = section(available, "upcoming")
    assert "<p>We are expecting multiple litters to be born in December 2026.</p>" in upcoming
    assert "was born on" not in upcoming and "is expected in" not in upcoming, "today every litter on record has its kittens listed"

    add_litter(id="P.2", expected="2027-03", note="Sire and queen to be announced.")(scratch)
    add_litter(id="O.2", born=datetime.date(2026, 12, 20))(scratch)
    process = build(scratch, tmp_path / "out", staging=True)
    assert process.returncode == 0, output(process)
    upcoming = section((tmp_path / "out" / "availablekittens.html").read_text(encoding="utf-8"), "upcoming")
    born = '<p>Litter O.2 was born on <time datetime="2026-12-20">December 20, 2026</time>. More information will come soon.</p>'
    expected = "<p>Litter P.2 is expected in March 2027.</p>"
    assert born in upcoming and expected in upcoming and "<p>Sire and queen to be announced.</p>" in upcoming
    assert upcoming.index(born) < upcoming.index(expected) < upcoming.index("We are expecting multiple litters")


def test_with_no_kitten_available_the_page_points_to_the_waitlist(scratch, tmp_path):
    def reserve_all(kittens):
        for record in kittens:
            if record["status"] == "available":
                record["status"] = "waitlist_only"
    edit_yaml(scratch / "_data" / "kittens.yml", reserve_all)
    process = build(scratch, tmp_path / "out", staging=True)
    assert process.returncode == 0, output(process)
    html = (tmp_path / "out" / "availablekittens.html").read_text(encoding="utf-8")
    first = section(html, "available-now")
    assert cards(first) == []
    assert "No kitten is open for anyone to reserve right now." in first
    assert '<a class="button" href="/winterfell-kittens/adoptionapplication#apply">Apply to join the waitlist</a>' in first
    waitlist = section(html, "waitlist-first")
    assert names(waitlist) == ["Orion", "Nissa Nissa"]
    assert all('<span class="status status--waitlist-only">Waitlist first</span>' in card and "Apply for" not in card for card in cards(waitlist))
    headings = read_page(html).headings_at(2)
    assert headings[:3] == ["Available now", "Waitlist first", "How reservations work"]


def test_each_kitten_still_here_shows_one_photo_slot_and_the_blocker_counts_them(available, gallery, preview_site):
    waiting = kittens_without_photo(ROOT)
    assert available.count("data-photo-placeholder") == gallery.count("data-photo-placeholder") == len(waiting) == 17
    listed = (preview_site / "preview-map.html").read_text(encoding="utf-8")
    assert f"Photo to come: {len(waiting)} for kittens still here" in listed


def test_both_pages_pass_the_link_check_and_link_to_each_other(preview_site, available, gallery):
    assert check_built(preview_site, load_settings(ROOT, staging=True), load_legacy(ROOT)).problems == []
    assert '<a class="button button--outline-light" href="/winterfell-kittens/kittens">Kitten gallery</a>' in available
    assert '<a class="button button--light" href="/winterfell-kittens/availablekittens">See available kittens</a>' in gallery


# The Kitten gallery

def test_the_gallery_keeps_its_wix_title_and_lists_the_kittens_still_here_by_litter(gallery):
    page = read_page(gallery)
    assert page.title == "Kittens (List) | Winterfellcats"
    assert page.headings_at(1) == ["Available Siberian Kittens"]
    assert page.headings_at(2) == ["Kittens list"]
    assert page.headings_at(3) == ["Litter N.2", "Born September 29, 2026", "Litter L.2", "Litter K.2", "Born September 12, 2026",
                                   "Born July 7, 2026", "Born April 29, 2026"], "newest litter first"
    assert sorted(names(gallery, level=4)) == sorted(kitten["name"] for kitten in HERE)
    assert "Apply for" not in section(gallery, "list"), "the gallery shows kittens. Available Kittens takes the applications"
    assert 'Born <time datetime="2026-09-12">September 12, 2026</time>' not in section(gallery, "litter-born-2026-09-12-title").split("<div class=\"cards\">")[0], \
        "a group headed by its birth date does not repeat the date"
    assert "4 kittens, Winterfell international breeder collaboration" in gallery


def test_the_gallery_shows_its_kittens_in_steps_of_24_once_there_are_more(gallery):
    assert '<div class="groups" data-show-more="24">' in gallery
    counts = [int(count) for count in re.findall(r'data-group data-count="(\d+)"', gallery)]
    assert counts == [3, 1, 1, 6, 4, 1, 1] and sum(counts) == len(HERE)
    assert '<button class="button button--outline" type="button" data-show-more-button hidden>Show more kittens</button>' in gallery
    assert " hidden" not in section(gallery, "list").split("data-show-more-button")[0], "without scripts every litter is shown"


def test_moving_the_earlier_listings_to_the_gallery_is_one_setting_and_the_parity_check_asks_for_both_baselines(scratch, tmp_path):
    facts(lambda data: data.update(earlier_listings="gallery"))(scratch)
    process = build(scratch, tmp_path / "out", staging=True)
    assert process.returncode == 0, output(process)
    site = tmp_path / "out"
    available = (site / "availablekittens.html").read_text(encoding="utf-8")
    gallery = (site / "kittens.html").read_text(encoding="utf-8")

    assert 'aria-labelledby="earlier"' not in available and "<details class=\"litter\"" not in available
    assert len(cards(available)) == len(HERE)
    assert "Every kitten we have raised is in the Kitten gallery, litter by litter." in available

    assert read_page(gallery).headings_at(1) == ["Kitten gallery"]
    assert len(cards(gallery)) == 115
    assert gallery.count('class="card card--plain"') == len(HOME), "a kitten that is home and has no photo is shown in words"
    assert gallery.count("data-photo-placeholder") == len(HERE)
    assert "<h3 id=\"litter-e-2-title\" tabindex=\"-1\">Litter E.2</h3>" in gallery
    assert '<p class="group__note">This litter was produced in collaboration with another breeder.' in gallery
    counts = [int(count) for count in re.findall(r'data-group data-count="(\d+)"', gallery)]
    assert len(counts) == 31 and sum(counts) == 115 + 1, "every litter, and litter E.2 counts as one"

    # The move changes what both pages say, so the parity check stops it until both
    # baselines record it. That is the work of the chunk that makes the move.
    problems = check_parity(site, scratch, load_legacy(ROOT)).all_problems
    assert any(problem.startswith("/availablekittens: text: ") and problem.endswith("At least 90% must stay.") for problem in problems)
    assert "/kittens: the top heading is ['Kitten gallery'], but the baseline says it changes to 'Available Siberian Kittens'." in problems


# Photos on the pages

def test_a_photo_replaces_the_slot_and_is_offered_in_three_sizes_and_two_formats(scratch, tmp_path):
    add_photo(scratch, "kittens/orion-1.jpg", size=(1800, 1350))
    kitten("Orion", lambda record: record.update(photos=["kittens/orion-1.jpg"]))(scratch)
    process = build(scratch, tmp_path / "out", staging=True)
    assert process.returncode == 0, output(process)
    assert "16 still here without a photo" in output(process)
    site = tmp_path / "out"
    card = cards(section((site / "availablekittens.html").read_text(encoding="utf-8"), "available-now"))[0]
    base = "/winterfell-kittens/assets/photos/kittens/orion-1"
    assert "data-photo-placeholder" not in card
    assert f'<source type="image/webp" srcset="{base}-480.webp 480w, {base}-960.webp 960w, {base}-1600.webp 1600w"' in card
    assert f'<img src="{base}-960.jpg" srcset="{base}-480.jpg 480w, {base}-960.jpg 960w, {base}-1600.jpg 1600w"' in card
    assert 'alt="Orion: Blue with White, male kitten" width="960" height="720" loading="lazy" decoding="async">' in card
    for width in (480, 960, 1600):
        for kind in ("webp", "jpg"):
            assert (site / "assets" / "photos" / "kittens" / f"orion-1-{width}.{kind}").is_file()
    assert not (site / "photos").exists(), "the photo as it was sent is never published"
    assert not (site / "assets" / "photos" / "manifest.json").exists()
    assert check_built(site, load_settings(scratch, staging=True), load_legacy(scratch)).problems == []
    assert "Photo to come: 16 for kittens still here (Nissa Nissa," in (site / "preview-map.html").read_text(encoding="utf-8")


def test_a_photo_without_its_sized_copies_stops_the_build(scratch, tmp_path):
    add_photo(scratch, "kittens/orion-1.jpg")
    kitten("Orion", lambda record: record.update(photos=["kittens/orion-1.jpg"]))(scratch)
    fails_with(scratch, tmp_path, "photos/kittens/orion-1.jpg has no sized copies yet. Run scripts/build_photos.py.", photos=False)

    assert build(scratch, tmp_path / "ok", staging=True).returncode == 0, "the image step makes them"
    add_photo(scratch, "kittens/orion-1.jpg", size=(1200, 900))
    fails_with(scratch, tmp_path, "photos/kittens/orion-1.jpg has changed since its sized copies were made. Run scripts/build_photos.py.", photos=False)


def test_a_photo_that_is_too_heavy_stops_the_build(scratch, tmp_path):
    file = add_photo(scratch, "kittens/orion-1.jpg")
    file.write_bytes(file.read_bytes() + b"\0" * 600_000)
    kitten("Orion", lambda record: record.update(photos=["kittens/orion-1.jpg"]))(scratch)
    fails_with(scratch, tmp_path, "photos/kittens/orion-1.jpg is 6", "KB. A photo is committed at 500 KB or less.", photos=False)


def test_once_every_kitten_has_a_photo_no_slot_is_left(launch_ready):
    source, site = launch_ready
    assert kittens_without_photo(source) == []
    for name in ("availablekittens.html", "kittens.html"):
        html = (site / name).read_text(encoding="utf-8")
        assert "data-photo-placeholder" not in html
        assert html.count("<picture>") == len(kittens_here(source)) == 17
