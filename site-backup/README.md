# Winterfell Siberian Kittens — Site Backup

Two backups of the original Wix site live here. Neither is ever published: the folder is left out of the build, and the URL check fails if any of it reaches the built site.

## 1. `snapshot/` — the record the checks use

Written by `scripts/snapshot_site.py` (the **Snapshot the live site** workflow). Do not edit it by hand.

It covers all 27 addresses in `_data/legacy_urls.yml`, each in the desktop and the phone layout, and is what the parity checks compare the rebuilt site against.

| Path | Holds |
|---|---|
| `snapshot/SUMMARY.md` | What was captured, and anything that needs attention |
| `snapshot/raw/` | Every answer exactly as Wix sent it, gzipped: pages, sitemaps, `robots.txt`, the blog feed |
| `snapshot/pages/<address>.json` | What search engines see: status, title, description, canonical, headings, links, structured data, images |
| `snapshot/text/<address>.<layout>.txt` | The page's own text, without the site-wide menu and footer |
| `snapshot/images.json` | Every image and where it is used. The photo files themselves are stored outside the repo |
| `snapshot/sitemap.json` | The addresses in the live sitemaps, compared with the address list |
| `snapshot/fetch.json` | The log of every request: when, status, size, checksum |

`extract` can be re-run at any time without the network and always gives the same files from `raw/`:

```sh
python3 scripts/snapshot_site.py extract
```

## 2. The first backup (below)

Captured on **2026-12-26** before the rebuild: 13 of the 27 addresses, desktop layout only, without images. It stays as a reference until `snapshot/` is in the repo, and can be removed after that.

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
