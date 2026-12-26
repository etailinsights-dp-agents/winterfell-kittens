# Winterfell Kittens — New Website Build

Rebuilding the Winterfell Siberian Kittens website from scratch.

**Live site being replaced:** [winterfellsiberiankittens.com](https://www.winterfellsiberiankittens.com)

---

## 📦 Original Site Backup

A full backup of the original Wix site was captured on **2026-12-26** prior to the rebuild.

→ [`site-backup/`](./site-backup/) — raw HTML + cleaned text extracts for all 13 pages

Use the backup as a reference for:
- Preserving copy and content during the rebuild
- Understanding the original page structure
- Checking what existed on any given page before it was replaced

The `site-backup/text-extracts/` folder has script-stripped readable versions of each page — the most useful reference for content work.

---

## 📋 Audit

A full site audit was conducted at the same time as the backup. Key findings:

- Platform: Wix (684KB homepage, bloated/slow)
- Duplicate H1 tags on homepage
- Broken header hierarchy (H6 used for features, H4 for sections — skips H2/H3)
- Inconsistent brand name across title tags, domain, and social
- No LocalBusiness / Breeder schema (JSON-LD)
- `/about` returns 404
- URL slugs missing hyphens (e.g. `/availablekittens` → `/available-kittens`)
- Strong content depth — FAQs, breed info, waitlist, kitten pickup guide are worth preserving

---

## Pages to Build

| New URL | Original URL | Notes |
|---|---|---|
| `/` | `/` | Homepage |
| `/available-kittens` | `/availablekittens` | |
| `/kittens` | `/kittens` | Clarify vs available-kittens |
| `/adoption-application` | `/adoptionapplication` | Key conversion page |
| `/adoption-application/waitlist` | `/adoptionapplication/waitlist` | |
| `/contact` | `/contact` | |
| `/faq` | `/faqs` | |
| `/blog` | `/blog` | |
| `/kitten-pickup` | `/kittenpickup` | |
| `/kitten-supplies` | `/kittensupplies` | |
| `/parents-baby-book` | `/parentsbabybook` | |
| `/siberian-breed` | `/siberianbreedinformation` + `/siberianbreedstandards` | Merge two pages |
| `/about` | *(404 on original)* | Build fresh |
