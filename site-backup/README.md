# Winterfell Siberian Kittens — Site Backup

Nothing in this folder is ever published: it is left out of the build, and the URL check fails if any of it reaches the built site.

## 1. `snapshot/` — private, and not in the repo

The full record of the Wix site is written by `scripts/snapshot_site.py` (the **Snapshot the live site** workflow). It covers all 27 addresses in `_data/legacy_urls.yml`, each in the desktop and the phone layout.

**It is never committed.** The Wix pages label each placed kitten with the buyer's first name, last initial and town, and this repo is public. Git ignores `snapshot/`, and `scripts/check_privacy.py` fails the checks if a buyer's label is committed anywhere. Keep the snapshot in private storage that will last.

| Path | Holds |
|---|---|
| `snapshot/SUMMARY.md` | What was captured, and anything that needs attention |
| `snapshot/raw/` | Every answer exactly as Wix sent it, gzipped: pages, sitemaps, `robots.txt`, the blog feed |
| `snapshot/pages/<address>.json` | What search engines see: status, title, description, canonical, headings, links, structured data, images |
| `snapshot/text/<address>.<layout>.txt` | The page's own text, without the site-wide menu and footer |
| `snapshot/images.json` | Every image and where it is used |
| `snapshot/sitemap.json` | The addresses in the live sitemaps, compared with the address list |
| `snapshot/fetch.json` | The log of every request: when, status, size, checksum |

`extract` can be re-run at any time without the network and always gives the same files from `raw/`:

```sh
python3 scripts/snapshot_site.py extract
```

A page's title, description, headings and text enter the repo only when the chunk that rebuilds the page commits them, read by a person first and without the buyers' names.

## 2. The first backup (below)

Captured on **2026-12-26** before the rebuild: 13 of the 27 addresses, desktop layout only, without images. The text extract of Available Kittens was removed because it named buyers. The rest can go once the snapshot has a private home.

## Pages

| File | Title | Status | Raw Size |
|---|---|---|---|
| `about.html` | 404 Error: Page Not Found | ok | 2.0 KB |
| `adoption-application.html` | Adoption | Winterfellcats | ok | 802.4 KB |
| `adoption-waitlist.html` | Waitlist | Winterfellcats | ok | 640.7 KB |
| `available-kittens.html` | Available Kittens | Winterfellcats | ok | 24123.5 KB |
| `blog.html` | Blog | Winterfellcats | ok | 796.3 KB |
| `contact.html` | Contact | Winterfellcats | ok | 616.8 KB |
| `faq.html` | FAQ's | Winterfellcats | ok | 1297.1 KB |
| `index.html` | WinterfellCats | Siberian cat breeder | ok | 668.5 KB |
| `kitten-pickup.html` | Pickup or Delivery | Winterfellcats | ok | 600.4 KB |
| `kitten-supplies.html` | Kitten supplies | Winterfellcats | ok | 616.9 KB |
| `kittens.html` | Kittens (List) | Winterfellcats | ok | 712.5 KB |
| `parents-baby-book.html` | Parents Babybook | Winterfellcats | ok | 813.2 KB |
| `siberian-breed-information.html` | About Siberians | Winterfellcats | ok | 595.1 KB |
| `siberian-breed-standards.html` | Breed Standards | Winterfellcats | ok | 608.5 KB |

## Structure

- `*.html` — raw HTML from the live Wix site
- `text-extracts/*.txt` — cleaned readable text content (scripts/styles stripped)
- `README.md` — this file

## Notes

- `/about` returns 404 on the original site — page does not exist
- Raw HTML files are large (Wix ships all JS inline); use text-extracts for content reference
- `available-kittens.html` is ~24MB — heavy image/gallery page
