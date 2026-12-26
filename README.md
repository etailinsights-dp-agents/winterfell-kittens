# Winterfell Siberian Kittens: the new website

A rebuild of [winterfellsiberiankittens.com](https://www.winterfellsiberiankittens.com) as a static Jekyll site, replacing the Wix site.

**Status: Chunk 0 of the build plan (foundations).** Nothing on the live site has changed.

The preview is published at <https://etailinsights-dp-agents.github.io/winterfell-kittens/> on every push to `main`. It is hidden from search engines, and its [preview map](https://etailinsights-dp-agents.github.io/winterfell-kittens/preview-map) lists every address with what is built so far.

## The one rule

The site's search rankings must survive the move. So every address the Wix site answers on keeps answering here, and no page is renamed.

All 27 of those addresses live in one file, [`_data/legacy_urls.yml`](_data/legacy_urls.yml): 19 are rebuilt at their exact address and 8 retire behind a redirect to the nearest kept page. The redirect stubs, the preview's placeholders and the URL checks are all generated from that file. To add an address, add one entry there.

## What is in the repo

```text
_config.yml             production settings: the live address, the post address pattern
_config.staging.yml     the three settings that differ on the preview: url, baseurl, staging
_data/legacy_urls.yml   every live address and what it becomes
_data/spike.yml         test pages for the address test on GitHub Pages (temporary)
_layouts/ _includes/    page shells: default, redirect, placeholder, preview map
_plugins/               redirect stubs, placeholders and the build guards
_posts/                 the blog post, at its Wix address
assets/                 styles (only the preview's, until Chunk 1)
scripts/                the build script, the privacy and URL checks, the launch report, the Wix snapshot
tests/                  tests for the build and the scripts
.github/                checks on pull requests, the preview deploy, the Wix snapshot
site-backup/            the first backup of the Wix site, never published
SPEC.md                 the site audit, the rebuild spec and the build plan
```

[`SPEC.md`](SPEC.md) is the full plan this repo follows: the audit of the Wix site, the rebuild spec, and the build plan in nine chunks.

## One-time setup of the repo

1. **Switch on Pages.** In the repo's Settings, under Pages, set the source to **GitHub Actions**.
2. **Protect `main`.** Require a pull request, and require the check named **Build and check** to pass before merging.

## Run it

You need Ruby 3.3.14 with Bundler and Python 3.13. The versions are pinned in `.ruby-version` and `.python-version`.

```sh
bundle install
pip install -r requirements.txt

scripts/build.sh preview        # checks privacy, builds the preview into _site, checks every address
python3 -m pytest               # runs the tests (they build the site for real)

bundle exec jekyll serve --config _config.yml,_config.staging.yml
# then open http://localhost:4000/winterfell-kittens/preview-map
```

## What the build refuses to do

These rules are enforced by the build itself, in `_plugins/`, so they cannot be skipped.

- **Settings that contradict each other.** A preview build must use its own address, and a production build must use the live one. A preview can never be published at the live address, and a production build can never carry the preview's `noindex`.
- **A broken address list.** A duplicate, a misspelled field, a redirect to an address that is not kept, or a real page sitting on a retired address stops the build.
- **Going live unfinished.** A production build stops while any kept address has no finished page, or while a fact is still listed under `confirm` in `_config.yml`. The preview shows the same list of blockers on its preview map.

One more rule runs before every build, in `scripts/check_privacy.py`: no committed file may name a buyer. The Wix site labels each placed kitten with the buyer's first name, last initial and town, and this repo is public.

## What runs when

| When | Workflow | What it does |
|---|---|---|
| Every pull request | `checks.yml` | Checks that no file names a buyer, builds the preview, checks every address in the built files, runs the tests, and posts one report on the pull request. |
| Every push to `main` | `deploy.yml` | Builds and publishes the preview, then requests all 27 addresses from the published site (as written, with a trailing slash and with `.html`) and records how the host answered. |
| By hand | `snapshot.yml` | Saves every page of the live Wix site in both layouts, with what search engines see on each. Nothing is committed: the result is a workflow artifact, kept for three days. |

Each chunk of the build plan is one branch and one pull request. Merge with **Squash and merge**, so `main` holds one commit per chunk.

## The checks, by hand

```sh
python3 scripts/check_privacy.py                             # no file names a buyer
python3 scripts/check_urls.py built --site _site --staging   # the built files
python3 scripts/check_urls.py live --staging                 # the published preview
python3 scripts/launch_report.py                             # what still blocks a launch
python3 scripts/snapshot_site.py all                         # back up the live Wix site (private, see below)
```

## The Wix snapshot is private

`scripts/snapshot_site.py` saves every Wix page as it was sent, and from those pages the title, description, canonical address, headings, text, links and images of each. That is the record the rebuilt pages are compared with.

The Wix pages name buyers, so the snapshot never enters this repo. It is written to `site-backup/snapshot/`, which git ignores, or to the `wix-snapshot` artifact when the workflow runs it. Whoever runs it stores the folder somewhere private that will last.

A page's facts are committed only by the chunk that rebuilds that page, after a person has read them, and without the buyers' names.

## Rules for anyone editing

- Every internal link, image and stylesheet path goes through Jekyll's `relative_url` filter. The preview lives under `/winterfell-kittens`, and the URL check fails on a hard-coded root path.
- Every page sets its own `permalink`, with no trailing slash and no `.html`, matching its entry in the address list.
- The repo is public. Never commit a buyer's or applicant's name, a private link or a secret.
- `Gemfile.lock` pins every gem, and the workflows stop without it. After changing the `Gemfile`, run `bundle lock` and commit the result.
