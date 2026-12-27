# Winterfell Siberian Kittens: the new website

A rebuild of [winterfellsiberiankittens.com](https://www.winterfellsiberiankittens.com) as a static Jekyll site, replacing the Wix site.

**Status: Chunk 2 of the build plan (Kittens).** Home, Available Kittens and the Kitten gallery are built, and every kitten is a record in a data file. The other 16 kept pages are placeholders. Nothing on the live site has changed.

The preview is published at <https://etailinsights-dp-agents.github.io/winterfell-kittens/> on every push to `main`. It is hidden from search engines. Its [preview map](https://etailinsights-dp-agents.github.io/winterfell-kittens/preview-map) lists every address with what is built so far, and its [parts page](https://etailinsights-dp-agents.github.io/winterfell-kittens/preview-parts) shows the buttons, cards, labels, gallery and form fields that later pages are built from.

## The one rule

The site's search rankings must survive the move. So every address the Wix site answers on keeps answering here, and no page is renamed.

All 27 of those addresses live in one file, [`_data/legacy_urls.yml`](_data/legacy_urls.yml): 19 are rebuilt at their exact address and 8 retire behind a redirect to the nearest kept page. The redirect stubs, the preview's placeholders and the URL checks are all generated from that file. To add an address, add one entry there.

A rebuilt page also keeps the title, description and text of its Wix page. [`site-backup/baseline/`](site-backup/baseline) holds what each Wix page said, and `scripts/check_parity.py` compares every rebuilt page with it on every build. A difference passes only when the baseline lists it with its reason.

## What is in the repo

```text
_config.yml             production settings: the business name and place, the live address, the post address pattern
_config.staging.yml     the three settings that differ on the preview: url, baseurl, staging
_data/legacy_urls.yml   every live address and what it becomes
_data/nav.yml           the menu and the footer links
_data/kittens.yml       one record per kitten
_data/litters.yml       one record per litter: its letter and its birth date
_data/site.yml          facts that several pages print: the ages in weeks, the note on upcoming litters
_data/statuses.yml      the words for each kitten status, and what each means
_data/brand_images.yml  the name and place drawn into the share image and icons (written by a script)
_data/preview_samples.yml  made-up kittens for the preview's parts page
_data/spike.yml         test pages for the address test on GitHub Pages (temporary)
_layouts/               page shells: default, redirect, placeholder, preview map, parts page
_includes/              head, header, footer and the shared parts: photo, photo slot, kitten card, status label, gallery, form field
_plugins/               redirect stubs, placeholders, the page_url filter, the data rules and the build guards
_posts/                 the blog post, at its Wix address
pages/                  the rebuilt pages: Home, Available Kittens, Kitten gallery
photos/                 one prepared copy of each of her photos, never published as it is
assets/                 the stylesheet, the script, the two fonts, the share image and icons
scripts/                the build script, the checks, the launch report, the Wix snapshot, the photo step, the font and picture makers
tests/                  tests for the build and the scripts
.github/                checks on pull requests, the preview deploy, the Wix snapshot
site-backup/            what the Wix pages said (baseline/) and the first backup, never published
package.json            Lighthouse and axe-core, for the checks only
SPEC.md                 the site audit, the rebuild spec and the build plan
```

[`SPEC.md`](SPEC.md) is the full plan this repo follows: the audit of the Wix site, the rebuild spec, and the build plan in nine chunks.

## One-time setup of the repo

1. **Switch on Pages.** In the repo's Settings, under Pages, set the source to **GitHub Actions**.
2. **Protect `main`.** Require a pull request, and require the check named **Build and check** to pass before merging.

## Run it

You need Ruby 3.3.14 with Bundler, Python 3.13, Node 22 and Google Chrome. The versions are pinned in `.ruby-version`, `.python-version` and `.node-version`.

```sh
bundle install
pip install -r requirements.txt
npm ci

scripts/build.sh preview        # checks privacy and photos, builds the preview into _site, checks addresses, markup and parity
python3 scripts/check_layout.py --site _site --staging   # opens every page in Chrome at seven widths
python3 scripts/check_speed.py --site _site --staging    # Lighthouse on a simulated phone
python3 -m pytest               # runs the tests (they build the site and open pages for real)

bundle exec jekyll serve --config _config.yml,_config.staging.yml
# then open http://localhost:4000/winterfell-kittens/
```

## What the build refuses to do

These rules are enforced by the build itself, in `_plugins/`, so they cannot be skipped.

- **Settings that contradict each other.** A preview build must use its own address, and a production build must use the live one. A preview can never be published at the live address, and a production build can never carry the preview's `noindex`.
- **A broken address list.** A duplicate, a misspelled field, a redirect to an address that is not kept, or a real page sitting on a retired address stops the build.
- **A record that breaks the rules.** A kitten without a litter, an unknown status, a go-home date under 12 weeks after the birth, a photo that is missing or too heavy, or a field the data model does not know stops the build, with the record named. A field for a buyer or a family is refused by name.
- **Going live unfinished.** A production build stops while any kept address has no finished page, while a fact is still listed under `confirm` (in `_config.yml`, in `_data/site.yml`, in a page's front matter or on a record), or while a "Photo to come" slot is left, on a page or for a kitten that is still here. The preview shows the same list of blockers on its preview map.
- **A menu that drops a page.** Every kept page must be linked from the menu or the footer in `_data/nav.yml`, and the menu may link only to kept addresses. A link written with the `page_url` filter to any other address stops the build too.
- **Pictures that have fallen behind.** The share image and the icons carry the business name as pixels. When the name or the place in `_config.yml` changes, the build stops until `scripts/build_brand_images.py` has drawn them again.
- **A place that disagrees with itself.** `location` and `address` in `_config.yml` must name the same town and state.

Two more rules run before every build. `scripts/check_privacy.py`: no committed file may name a buyer. The Wix site labels each placed kitten with the buyer's first name, last initial and town, and this repo is public. `scripts/build_photos.py`: no photo may carry camera or place data, or be larger than 2000 px or 500 KB.

## Update the kittens

Until gate G2 is decided, the listings are kept by editing one data file. On GitHub that is the pencil button on [`_data/kittens.yml`](_data/kittens.yml), then "Propose changes", which opens a pull request. The checks run on it, and merging it publishes the change.

**Add a kitten.** Add a record at the top of `_data/kittens.yml`. Kittens appear on the pages in the order of the file.

```yaml
- name: Oberyn Martell
  litter: O.2
  sex: male
  color: Red Silver Mackerel Tabby
  status: waitlist_only
  note: Green collar.
```

If the litter is new, add it to [`_data/litters.yml`](_data/litters.yml) first. A kitten's birth date comes from its litter.

```yaml
- id: O.2
  born: 2026-12-20
```

**What each status does.**

| `status` | On Available Kittens | In the Kitten gallery |
|---|---|---|
| `available` | First, with an Apply button | Shown |
| `waitlist_only` | Under "Waitlist first" | Shown |
| `awaiting_deposit`, `reserved`, `on_hold` | Under "Reserved kittens", with the status in words | Shown |
| `placed` | Under "Earlier litters", folded by litter | Not shown, until the earlier listings move there |

**Reserve a kitten, or send it home.** Change its `status`. Nothing about the family is ever written down: not a name, not a town.

**The go-home date** is the birth date plus 12 weeks. Add `go_home_on: 2027-03-20` to a kitten whose pickup is later. The build refuses an earlier date.

**Announce a litter.** A litter with `expected: "2027-03"`, or with a birth date and no kitten yet, is announced under "Upcoming litters". The paragraph under it is `upcoming_litters` in [`_data/site.yml`](_data/site.yml).

**Add photos.** A photo is prepared before it is committed, because a photo taken at home can carry the home's coordinates and this repo is public. So photos go to the maintainer, never straight into the repo.

```sh
python3 scripts/build_photos.py prepare ~/Downloads/IMG_4031.jpeg   # writes photos/kittens/img-4031.jpg
mv photos/kittens/img-4031.jpg photos/kittens/oberyn-1.jpg
```

Then list the photo on the kitten's record. The first one is the kitten's own portrait. A kitten that is still here and has no photo shows a "Photo to come" frame, which blocks the launch.

```yaml
  photos:
    - kittens/oberyn-1.jpg
```

**Ask the owner something.** Add `confirm: the question` to a record. The preview map lists it, and a production build stops until the line is removed.

## What runs when

| When | Workflow | What it does |
|---|---|---|
| Every pull request | `checks.yml` | Checks that no file names a buyer and that every photo is ready to be public, makes the sized copies of the photos, and builds the preview, which checks every record. Checks every address, the markup of every page, and each rebuilt page against what the Wix page said. Opens every page in Chrome at seven widths for sideways scroll, text size, tap targets and accessibility. Measures speed with Lighthouse. Runs the tests, and posts one report on the pull request. |
| Every push to `main` | `deploy.yml` | Builds and publishes the preview, then requests all 27 addresses from the published site (as written, with a trailing slash and with `.html`) and records how the host answered. |
| By hand | `snapshot.yml` | Saves every page of the live Wix site in both layouts, with what search engines see on each. Nothing is committed: the result is a workflow artifact, kept for three days. |

Each chunk of the build plan is one branch and one pull request. Merge with **Squash and merge**, so `main` holds one commit per chunk.

## The checks, by hand

```sh
python3 scripts/check_privacy.py                             # no file names a buyer
python3 scripts/build_photos.py check                        # every photo is ready to be public
python3 scripts/check_urls.py built --site _site --staging   # every address and link in the built files
python3 scripts/check_html.py --site _site                   # one top heading, alt text, descriptions, ownership tags
python3 scripts/check_parity.py --site _site                 # each rebuilt page against what the Wix page said
python3 scripts/check_layout.py --site _site --staging       # seven widths: sideways scroll, text size, tap targets, accessibility
python3 scripts/check_speed.py --site _site --staging        # Lighthouse scores, largest paint, layout shift, page weight
python3 scripts/check_urls.py live --staging                 # the published preview
python3 scripts/launch_report.py                             # what still blocks a launch
python3 scripts/snapshot_site.py all                         # back up the live Wix site (private, see below)
```

The limits each check holds a page to are in [`SPEC.md`](SPEC.md) under "Acceptance criteria and checks".

## The Wix snapshot is private

`scripts/snapshot_site.py` saves every Wix page as it was sent, and from those pages the title, description, canonical address, headings, text, links and images of each. That is the record the rebuilt pages are compared with.

The Wix pages name buyers, so the snapshot never enters this repo. It is written to `site-backup/snapshot/`, which git ignores, or to the `wix-snapshot` artifact when the workflow runs it. Whoever runs it stores the folder somewhere private that will last.

A page's facts are committed only by the chunk that rebuilds that page, after a person has read them, and without the buyers' names.

## Rules for anyone editing

- A link to a page is written `{{ "/kittens" | page_url }}`, with the address as it stands in the address list. An image, script or stylesheet path goes through Jekyll's `relative_url` filter. The preview lives under `/winterfell-kittens`, and the URL check fails on a hard-coded root path.
- Every page sets its own `permalink`, with no trailing slash and no `.html`, matching its entry in the address list.
- A page that is rebuilt gets a baseline in `site-backup/baseline/` in the same pull request: what the Wix page said, read by a person first and without buyers' names. The parity check fails without it.
- The business name, the place and every other fact about the business are printed from `_config.yml`. Do not type them into a page.
- Where one of her photos is still to come, use `{% include photo-slot.html what="..." %}`. It shows a labeled frame on the preview and blocks the launch until a real photo replaces it.
- A photo is shown with `{% include photo.html %}`, from the sized copies that `scripts/build_photos.py` makes. The copies in `assets/photos/` are not committed.
- The kitten pages print the lists in `site.data.kitten_lists`, which `_plugins/kitten_data.rb` makes from the records. A page does not sort or filter kittens itself.
- A date is printed with the `long_date` filter, so that every date on the site is written the same way.
- A fact that waits for the owner is listed under `confirm`, with the question: in `_config.yml`, in `_data/site.yml`, in a page's front matter, or on a record.
- Text under 16 px is allowed only for the label classes listed under "Labels" in `assets/css/site.css`, and never under 14 px.
- The fonts and the share image are made by `scripts/build_fonts.py` and `scripts/build_brand_images.py`. Run the script and commit its output; do not edit the files by hand.
- The repo is public. Never commit a buyer's or applicant's name, a private link or a secret.
- `Gemfile.lock` pins every gem, and the workflows stop without it. After changing the `Gemfile`, run `bundle lock` and commit the result.
