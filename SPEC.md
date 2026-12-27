# Winterfell Siberian Kittens: site audit and rebuild spec

Dec 26, 2026 · @DarrenETI

## Summary

Rebuild the site rather than patch it. The brand idea and the breeder’s credentials are strong, but two fixed-width layouts, AI art where her cats should be, and a 116-listing page with 2 kittens available hide both. Part 1 is the audit behind that verdict, Part 2 is the build spec and Part 3 is the build plan. This document supersedes the site audit report and the rebuild spec drafted on 26 December 2026. Status: draft for owner review. The repo holds a copy as SPEC.md, refreshed with each chunk.

| Item | Value |
| --- | --- |
| Current site | winterfellsiberiankittens.com, built in the classic Wix editor |
| New site | Jekyll on GitHub Pages for now, repo `etailinsights-dp-agents/winterfell-kittens` |
| Live URLs | 27 in the sitemaps: 19 stay at their exact address, 8 retire behind redirects |
| Waiting on | 6 owner decisions, listed under Decision gates |

Three rules drive every section of the spec. The first is the owner’s main concern and outranks the other two:

1. **Rankings first.** Every page that exists today keeps its exact address, title, description and text at launch, so no ranking signal has to survive a redirect or a rewrite. The move from Wix to plain HTML does not itself affect ranking (Leaving Wix for plain HTML).
2. **One responsive layout, real photos first.** One fluid layout replaces the separate desktop and phone layouts, and her own cats lead every page.
3. **One source of truth.** Each fact (name, location, fees, dates, kitten status) is stored once and printed everywhere from that one place.

## Part 1: Audit

### Scope and method

The audit judges the site as a visitor meets it, on a laptop and on a phone, and checks the markup facts that matter for the move.

| Method | What it covered |
| --- | --- |
| Run in desktop Chrome, window 1355 px wide | Home, Available Kittens, Adoption, Kings & Queens, FAQ, Kittens: layout width, fonts, colors, menus, page length, load timing, contrast |
| Run with Wix’s phone layout forced on (`?showMobileView=true`) | Home, Available Kittens, Adoption: the 320 px layout, the phone menu, the application form |
| Inspected in the repo backup (`site-backup/`) | Headings, structured data, alt text, meta tags and internal links on 12 pages |
| Read page by page | All 18 menu pages, the blog post and 6 unlisted pages: content, facts, typos |
| Fetched | The live sitemaps: 27 distinct URLs |
| Not verified | A physical phone, real-device load times, Search Console data |

Every measurement is a single run taken on 26 December 2026, not a lab test. Appendix B lists the numbers.

### What to keep

The identity, the credentials and the depth of content are assets, and the rebuild keeps all three.

- **The Winterfell identity.** The name, the alphabetical litter names and the northern mood are memorable and match her social accounts.
- **The dark aurora palette and serif headlines.** Near-black, plum and lavender with a serif display face already read as her brand.
- **Specific, checkable credentials.** TICA registration with a verification link, heart scans and genetic testing of the parents, a one-year health guarantee, 30 days of Trupanion cover, and kittens kept until 12 to 14 weeks.
- **A fully explained adoption process.** Waitlist, selection, deposits, pickup and delivery are all written down.
- **Real kitten photos.** The galleries hold good photos of actual kittens. They are just not the first thing a visitor sees.
- **Community proof.** A private Facebook group of more than 100 adopter families and a shared photo folder for each litter.

### Findings

Four findings cost her buyers or trust today. The rest make the site harder to use or harder to believe.

**Blockers**

- **B1. Neither layout is responsive.** The desktop site is a fixed canvas: in a 1355 px window the page is 1474 px wide and the home headline starts 81 px off-screen. Phones get a separate fixed 320 px layout, where about half the home-page text is set at 10 px, roughly 12 px once an iPhone scales it.
- **B2. AI art stands in for her cats.** Three home-page pictures carry “ChatGPT Image” filenames and the hero is a fantasy castle illustration. On Available Kittens, each of five galleries sampled opens with an AI-style portrait of a person before any photo of the kitten. For online kitten sales that reads as a scam signal, and it hides her real photos.
- **B3. Available Kittens is mostly unavailable.** 116 listings, 2 available. The other 114 are reserved or home, and nearly all print the buyer’s first name, last initial and town. The page runs roughly 70 phone screens, loads about 8 MB of page data and needed 7.4 s to become ready on a desktop computer. The one “Available” label is white on pale blue: a contrast ratio of 1.18 to 1, against the 4.5 to 1 minimum for text.
- **B4. The application is buried and off-brand.** In the phone layout the form, 22 questions across 26 controls, starts three screens down, uses a blue-violet theme that matches nothing else, and has typos in its labels (“guarentee”, “Siberiean”, “temperment”).

**Should-fix**

- **S1. No design system.** The home page alone uses 5 font families, 10 text sizes and 10 text colors, and buttons change style within a single row.
- **S2. Navigation differs by device.** Desktop has 18 links with 6 visible in the bar; the phone menu has 9. “Available Kittens” appears twice in the header. Two pages claim to list available kittens, `/availablekittens` and `/kittens`, and the second opens with a blank card.
- **S3. Phone layout bugs.** An empty black band sits under the header on all three pages checked. Sections are reordered so a heading sits apart from its content. A floating back-to-top button covers text and form fields, and a permanent bottom bar shows a cut-off label (“Request F…”).
- **S4. Facts conflict from page to page.** Raleigh in the header, Apex on Contact and in the FAQ. Kitten selection at about 5 weeks (Adoption), 5 to 7 weeks (Waitlist) and 6 weeks or more (FAQ). Five spellings of the business name. A litter born 30 October 2026 listed as going home 23 January 2026. One queen labeled both active and retired.
- **S5. Trust leaks.** Three Wix template questions are still published at the end of the FAQ. The TikTok icon opens Wix’s own account. The footer says ©2023. “Hypoallergenic” is stated flatly in the logo line and the hero, while her own breed page says no breed is fully hypoallergenic. The “5 Star Ratings” badge shows no source. No price appears on any page read.
- **S6. Thin and leftover pages.** The socialization page is eight photos and a line of text at a misspelled address. Parents Babybook is 14 photos with no captions. Testimonials shows one quote in a three-slide carousel. The blog has one post, from September 2025. An empty booking page and a “coming soon” page are still in the sitemap.
- **S7. Markup that fails readers.** 7 of the 12 pages inspected have no H1, Home has two and Kittens has three. On Home, 11 of 20 images use a filename as alt text and 2 have none. The Waitlist page’s search description is a list of hashtags, and Blog and Kittens have none.

**Nits**

- **N1.** Typos on buttons and labels: “Available Kitens”, “Championship Gallary”, “Mackeral”, “Dominent”.
- **N2.** Hashtag blocks are printed as footer text on every page, misspellings included (“#stiberiancats”).
- **N3.** The social-share image is served from Wix’s servers and breaks at cutover.
- **N4.** Working notes are left in public copy (“will update picture soon”).

### SEO facts checked

Eight assumptions were checked before the spec was written. None calls for new work, and one, renaming addresses, would have added risk.

| Assumption | What the check found | Source |
| --- | --- | --- |
| Two H1s on a page hurt ranking | Google’s systems have no problem with multiple H1s. One H1 per page stays a rule here, for screen readers and consistency. | [Search Engine Land](https://searchengineland.com/?p=322909) |
| Heading order affects ranking | Order helps screen readers. For Google Search it does not matter. | [Google SEO Starter Guide](https://developers.google.com/search/docs/fundamentals/seo-starter-guide) |
| The site has no LocalBusiness markup | The home page already carries a LocalBusiness block: name, Apex NC, and links to Instagram, Facebook and YouTube. | `site-backup/index.html` |
| Business markup earns review stars | Google announced on 16 September 2019 that it no longer shows stars for a business’s own reviews. | [Google Search Central blog](https://developers.google.com/search/blog/2019/09/making-review-rich-results-more-helpful) |
| FAQ markup earns an expandable result | FAQ rich results stopped appearing on 7 May 2026. | [Google FAQ structured data](https://developers.google.com/search/docs/appearance/structured-data/faqpage) |
| Hyphenated addresses are worth a rename | A rename needs a redirect. Google prefers server-side redirects, and GitHub Pages can only offer the fallback, a meta refresh. | [Google redirects guide](https://developers.google.com/search/docs/crawling-indexing/301-redirects) |
| `/about` is a broken link | No page links to `/about` and it is not in the sitemap. Nothing is broken. | Live sitemaps, `site-backup/` |
| The home page is slow | Home finished loading in 1.3 s on a desktop. The slow page is Available Kittens. | Appendix B |

## Part 2: Rebuild spec

### Goals and scope

The rebuild is done when the four blockers are gone, every live URL still answers at its address, and the site can be kept current without a developer.

| Goal | Measured by |
| --- | --- |
| Keep search equity | All 27 live URLs answer at their exact address, and each kept page launches with its current title, description and text (Ranking protection) |
| One responsive layout | No sideways scroll and no clipped content from 360 px to 1920 px wide |
| Her cats lead | Every cat image is a photo of her own cat, and available kittens are the first listings shown |
| A working application path | The form is one tap from any page and can be completed on a phone |
| One source of truth | Each fact is stored once, and the build fails on conflicting or impossible data |
| Easy upkeep | A listing can be added or changed without editing HTML (gate G2) |

In scope:

- 19 pages rebuilt at their current addresses, 8 redirects, and three new pages (About, thank-you, not-found)
- Data files, the application and contact forms, automated checks, and the cutover

Out of scope:

- A new logo or new photography
- Online payments: deposits stay on Zelle, offline
- Member login and the private photo folders, which stay where they are
- Newsletter, ads and CRM

### Decision gates

Six owner decisions gate the work. Each has a recommended default, so building can start before every answer is in.

| Gate | Decision | Recommended default | Blocks | Status |
| --- | --- | --- | --- | --- |
| G1 | The one spelling of the business name | “Winterfell Siberian Kittens”, matching the domain and Instagram. The logo reads “Winterfell Cats” and stays as the short form unless she wants it redrawn. | Launch | Open |
| G2 | Who updates listings and photos after launch | The owner, through a form-style editor over the data files. Fallback: she sends changes to the maintainer. | Chunk 2 | Open |
| G3 | Where applications and messages are delivered and stored | A form service that emails her and keeps a copy in an account she owns (Forms) | Chunk 3 | Open |
| G4 | What is public: a price or range, a phone number, the location wording, the allergy wording | Publish a price range. Show a phone number only if she wants calls. “Apex, NC (Raleigh area)”. “Lower-allergen”, never “hypoallergenic” alone. | Content sign-off | Open |
| G5 | Photos: who supplies originals, and whether themed AI art stays | She supplies originals. No AI image of a cat anywhere. Themed art only as background decoration. | Chunk 1 | Open |
| G6 | Hosting and ownership: accept GitHub Pages’ business-use limit or deploy elsewhere, and who holds the repo, the domain and Search Console | Build host-neutral. She gets admin access to the repo and keeps the domain. Hosting is decided for now: GitHub Pages, reviewed before cutover (Stack and hosting). Her repo access, the domain and Search Console stay open. | Chunk 0 | Open |

### Leaving Wix for plain HTML: the effect on search ranking

Moving from Wix to plain HTML, also called raw or static HTML, does not lower a page’s ranking. Google ranks the page it receives, not the tool that made it. Moves lose rankings when addresses, titles or page text change, and the 19 kept pages keep all three at launch.

**Google does not rank by platform.** Its [technical requirements](https://developers.google.com/search/docs/essentials/technical) for appearing in Search are three: its crawler is not blocked, the page loads, and the page has content to index. None of them names a website builder.

In Google’s own video series, John Mueller said: “Hand-created webpages can be just as good” as those made by WordPress, Wix or Squarespace ([Search Engine Journal, July 2022](https://www.searchenginejournal.com/does-the-cms-matter-for-search-rankings/457580/)). In October 2025 he wrote that the mainstream builders do not differ in any basic way for search, and that static hosting is fine ([Search Engine Roundtable](https://www.seroundtable.com/google-best-cms-for-seo-40329.html)).

**Every page is already HTML.** HTML is the format every web page arrives in, whoever built it. Wix writes that HTML for her, and [its SEO features](https://wix.com/seo/features) are settings that place standard tags in it. The rebuild writes the same tags directly.

Google’s [JavaScript guide](https://developers.google.com/search/docs/crawling-indexing/javascript/javascript-seo-basics) says its crawler works well with pages whose HTML already holds all the content. Every page of the new site is built that way.

**What Google reads on a page stays the same or improves.** A script checks most of these rows on every pull request, and the Cutover checklist covers the rest.

| What Google reads | On Wix today | After the move |
| --- | --- | --- |
| Page address | 27 live addresses | 19 keep their exact address. 8 unlisted leftovers forward to a kept page. |
| Title and description | Typed into the Wix editor | Copied unchanged. Only three descriptions that are missing or broken today are written fresh. |
| Page text | As published | Carried over in full, with typos corrected |
| Links between pages | 18 menu links on a computer, 9 on a phone | Every kept page in the menu or footer of every page, and the blog post linked from Blog |
| Canonical tag, sitemap and `robots.txt` | Written by Wix | Written by the build, naming the same `www` addresses |
| Business markup | `WebSite` and `LocalBusiness` blocks | The same two blocks |
| Ownership tags for Google, Bing and Facebook | In the Wix pages | Copied into the new pages |
| Secure connection | Certificate from Wix | Certificate from the new host |
| Phone version | A separate layout fixed at 320 px wide | One layout that fits every screen |
| Speed | Available Kittens loads 8.3 MB of page data and takes 7.4 s to be ready | A limit of 1.5 MB, with the main content shown within 2.5 s |

**Two changes are ones Google measures.** Google [indexes and ranks from the phone version](https://developers.google.com/search/docs/crawling-indexing/mobile/mobile-sites-mobile-first-indexing) of a page and recommends one responsive layout, which the new site has. Its ranking systems also [use loading speed and layout stability](https://developers.google.com/search/docs/appearance/page-experience), which the speed limits target. Google still puts relevant content first, so this plan promises no gain from either.

**What the move takes on.** Wix writes the sitemap, the canonical tags and `robots.txt`, compresses images and supplies the security certificate without being asked. After the move the build does the first four and the host supplies the certificate. Each has a rule under SEO and structured data.

**What can still move.** GitHub Pages cannot send a server-side redirect, so the 8 retired addresses forward by meta refresh. Google’s [redirects guide](https://developers.google.com/search/docs/crawling-indexing/301-redirects) reads an instant one as permanent, but ranks a server-side redirect as the surest form, which is why gate G6 stays open. GitHub Pages also answers not-found when a kept address is typed with a trailing slash, which Wix accepts today. Chunk 6 closes that with forwarding stubs if the site stays on GitHub Pages. The new design also makes Google re-read every page, so positions can shift for a few weeks, as they would after a redesign inside Wix.

[Ranking protection](#mykgy5atba4.44854) lists every remaining risk with its control.

### Ranking protection

Keeping the search rankings the site has built is the owner’s first concern, so the launch changes the platform and the design and nothing else. Addresses, titles, descriptions and page text go live as they are today, and content improvements follow one at a time after the move has settled.

That follows Google’s own advice for site moves: [make changes one after the other, not all at once](https://developers.google.com/search/docs/crawling-indexing/site-move-with-url-changes), and move in a quiet season where there is one. No move can promise that nothing shifts. Google says rankings may fluctuate while it recrawls a site, and its [guide to changing hosting](https://developers.google.com/search/docs/crawling-indexing/site-move-no-url-changes) calls a short dip in crawling right after launch normal.

| Risk | How it could cost rankings | Control in this spec | What remains |
| --- | --- | --- | --- |
| An address changes | Its ranking signals must pass through a redirect | The 19 kept pages keep their exact path, so nothing is redirected | Nothing for kept pages |
| A retired address had value | A meta refresh is a weaker signal than a server redirect | Only 8 unlisted leftovers retire. Any that Search Console shows earning clicks or links stays a real page. | Low |
| Page text changes | A page stops matching searches it ranks for today | Text carries over in full, with corrections only. A script checks that each page keeps 90% of its words. | Low |
| Titles and descriptions change | They shape how a page is matched to searches and who clicks | Carried over unchanged at launch | Nothing at launch |
| Listings leave Available Kittens | The page loses the names, colors and places it may rank for | Earlier listings stay on the page, collapsed by litter, without family names | Low. Family names leave by design. |
| A page is hidden from search by mistake | A stray `noindex` removes it from results | The production build fails if the staging flag is on, and the URL script checks every kept page after cutover | Very low |
| The menu changes | A page loses the links that point to it | The 18 kept pages stay linked from every page, in the menu or the footer, and the blog post stays linked from Blog | Low |
| A trailing slash | Wix answers `/availablekittens/` today. GitHub Pages may not. | Tested on 26 December 2026: GitHub Pages answers 404 for the trailing-slash form of a kept page. A forwarding stub in a folder of the same name answers it, and so does a host with server-side redirects. Chunk 6 builds the stubs if the site stays on GitHub Pages. | Open until Chunk 6 or gate G6. The Search Console export will show whether any slash form has clicks or links. |
| Photo addresses change | Image-search results point at Wix’s servers | The same photos stay on the same pages, with descriptive file names and alt text | Image search has to re-read every photo. No move off Wix avoids this. |
| An address nobody listed | An old link returns not-found | The Search Console export adds every address with clicks or links to the legacy list | Low once the export is in |
| The design changes | Google re-evaluates each page’s layout and content | The one change accepted at launch. It is the reason for the rebuild. | Some movement in the first weeks is possible |
| A page and a folder share a name | /adoptionapplication and /sold-litters-b-i are each an address and also the folder for a page beneath them. A host can answer such a parent with a redirect to a trailing slash, or not at all. | Tested on 26 December 2026: all four addresses answer 200 on GitHub Pages, so the folder-style fallback is not needed. The pages beneath never move. | Nothing on GitHub Pages |

After launch:

1. Watch weekly for eight weeks against the Search Console baseline.
2. After four stable weeks, make one improvement at a time. Start with the pages that rank worst, then move old listings into the Kitten gallery, then tighten long pages.
3. Each improvement is one pull request, and its effect is read in Search Console two weeks later before the next one starts.

### Stack and hosting

The site is a Jekyll build in the existing GitHub repo, deployed as static files, and nothing in it depends on a single host.

| Layer | Choice | Reason |
| --- | --- | --- |
| Generator | Jekyll 4, pinned in a `Gemfile` | Shared layouts and data files give one source of truth. Jekyll and the pull-request workflow match the DTE sites. |
| Build | A GitHub Actions workflow on every pull request and on `main` | The automated checks and the image step run before anything is published |
| Plugins | `_plugins/legacy_redirects.rb`, `jekyll-sitemap`, `jekyll-feed` | Redirect stubs, the sitemap, and the blog feed at its current address |
| Repo | `etailinsights-dp-agents/winterfell-kittens`, public | Already holds `site-backup/` |
| Launch host | GitHub Pages for now, decided on 26 December 2026 and reviewed before cutover | See Hosting decision |
| Domain | `www.winterfellsiberiankittens.com`, unchanged | The address search engines already hold as canonical |
| Fonts and scripts | Two font families, self-hosted. No third-party scripts by default. | Speed and privacy |

#### Hosting decision

[GitHub’s limits page](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits) says Pages is not meant as free hosting for an online business or for sites mainly used for commercial transactions. This site takes no payments, but it is a business site. Under gate G6 the owner either accepts that limit, or the same repo deploys unchanged to a static host without it, such as Cloudflare Pages or Netlify. Those hosts also offer true server-side 301 redirects. Check their current terms before choosing. Because keeping rankings is her first concern, a host with server-side redirects is the recommended default: it answers the 8 retired addresses with real 301s and can answer trailing-slash forms too. GitHub Pages remains workable, with those two weaknesses. Decision on 26 December 2026: the build and staging run on GitHub Pages for now, and the choice is reviewed before cutover with the Chunk 0 test results. Those results are in: every listed address answers on GitHub Pages, and the trailing-slash form of a kept page answers 404 (Ranking protection).

GitHub Pages limits to design for: a 1 GB repository, a 1 GB published site, 100 GB of traffic a month, and a 10-minute deploy. Photos are therefore resized before they are committed (Design system: Imagery).

#### Environments

| Environment | Address | Search engines | Use |
| --- | --- | --- | --- |
| Local | `localhost:4000` | Not reachable | Development |
| Staging | `etailinsights-dp-agents.github.io/winterfell-kittens/` | Blocked with `noindex` on every page, plus a visible “Preview” banner | Owner review, URL checks, speed checks |
| Production | `www.winterfellsiberiankittens.com` | Indexed | The live site |

Rules:

- Staging and production differ in exactly two settings, `url` and `baseurl`, plus one `staging: true` flag that turns on `noindex`, the banner and test-marked form submissions. They live in `_config.yml` and `_config.staging.yml`.
- Every internal link, image and stylesheet path goes through Jekyll’s `relative_url` filter. The build fails on a hard-coded root-relative path.
- Canonical tags always name the production address, on staging too.
- The repo is public: no buyer or applicant data, no private folder links and no secrets are ever committed. A check reads every committed file for a buyer’s label before each build.
- Before launch the owner, or someone she names, gets admin access to the repo, and the README explains how to hand the repo and the domain to another maintainer.

### URL plan

All 27 live URLs keep answering: 19 are rebuilt at their exact address and 8 retire behind redirects to the nearest live page.

Rules:

1. **Kept pages keep their exact path**, with no trailing slash and no `.html`. A page sets `permalink: /availablekittens`, Jekyll writes `availablekittens.html`, and GitHub Pages serves that file at `/availablekittens`. The address, the canonical tag and every inbound link stay as they are.
2. **Retired addresses get a redirect stub**: an instant meta refresh plus a canonical tag, generated from the legacy list by `_plugins/legacy_redirects.rb`. On a host with server-side redirects the same list is emitted as 301 rules instead.
3. **Nothing is renamed.** Only new pages get new addresses.
4. **Blog posts keep the Wix pattern.** `_config.yml` sets `permalink: /post/:title` for posts, not a `/blog/` pattern, and the existing post’s slug is set to match its live address exactly. The blog index stays at `/blog` and the feed at `/blog-feed.xml`.
5. **Search data can overrule a retirement.** If Search Console shows a retired address earning clicks, it is rebuilt as a real page.
6. **One list drives everything.** `_data/legacy_urls.yml` holds all 27 addresses and what each becomes. The redirect stubs and the URL check are both generated from it.
7. **Chunk 0 proves rules 1, 2 and 4 on staging** with a scripted request to every address. Two addresses, `/adoptionapplication` and `/sold-litters-b-i`, are each also the folder for a page beneath them. If the host mishandles a parent, that parent is built folder-style and answers through the host’s own 301 to a trailing slash. The pages beneath keep their addresses in every case. On a host with server-side redirects the retired `/sold-litters-b-i` is a rule instead of a file, and that conflict disappears.

#### Pages kept at their current address (19)

| Address | Page | What changes |
| --- | --- | --- |
| `/` | Home | Rebuilt |
| `/availablekittens` | Available Kittens | Available kittens come first. Earlier listings stay on the page, without family names. |
| `/kittens` | Kitten gallery | Keeps its current list at launch and becomes the full archive later. Today it is a second “available” list. |
| `/adoptionapplication` | Adoption: how it works, and the application | Form moves within one tap of the top |
| `/adoptionapplication/waitlist` | Waitlist | Rebuilt |
| `/kittenpickup` | Pickup and delivery | Rebuilt |
| `/kittensupplies` | Kitten supplies | Rebuilt as a checklist |
| `/sold-litters-b-i/kittensocialziation` | How we raise our kittens | Gains real content. The misspelled address stays. |
| `/sireandqueens` | Kings & Queens | Built from cat records |
| `/titlesandshows` | Titles & shows | Built from cat records |
| `/parentsbabybook` | Parents’ baby book | Built from cat records, with captions |
| `/siberianbreedinformation` | About Siberians | Rebuilt |
| `/siberiancolorsandpatterns` | Colors & patterns | Rebuilt as a photo glossary |
| `/siberianbreedstandards` | Breed standard | Rebuilt |
| `/faqs` | FAQ | 22 real questions; the 3 template questions go |
| `/testimonials` | Testimonials | Real quotes only |
| `/blog` | Blog | Rebuilt |
| `/post/welcoming-your-winterfell-siberian-kitten-home-tips-for-a-smooth-transition` | Blog post | Kept at its address |
| `/contact` | Contact | Rebuilt |

#### Addresses retired behind a redirect (8)

| Address | What it is today | Redirects to |
| --- | --- | --- |
| `/sold-litter-a` | Archive of Litter A, 2023 | `/kittens` |
| `/copy-of-kittens` | A second copy of the Litter A archive | `/kittens` |
| `/sold-litters-b-i` | Archive of about 44 kittens from eight litters, 2023 to 2024 | `/kittens` |
| `/litter/a-litter---available` | Litter A listing from late 2023 | `/kittens` |
| `/litter/blitter---available` | Litter listing from 2023 (not read) | `/kittens` |
| `/litter/c-litter--waiting` | Litter listing from 2023 (not read) | `/kittens` |
| `/book-online` | Empty booking page | `/adoptionapplication` |
| `/coming-soon-02` | Placeholder for scheduling a pickup | `/kittenpickup` |

#### New addresses and files

- `/about`: a new page about her and the cattery, built in Chunk 5. It has never existed, so nothing redirects to it.
- `/thanks`: the confirmation page after either form, marked `noindex`.
- `/404.html`: the not-found page. It retries once without a trailing slash, then offers Available Kittens, Adoption and Contact.
- `/blog-feed.xml` stays at its current address through the `jekyll-feed` path setting.
- `/sitemap.xml` lists the 19 kept pages plus About. Stubs and `/thanks` are left out.

### Navigation

One menu, defined once in `_data/nav.yml`, serves every screen size: six items and a single “Apply” button.

| Menu item | Pages under it |
| --- | --- |
| Available Kittens | Direct link |
| Adoption | How it works and application, Waitlist, Pickup and delivery, Kitten supplies, How we raise our kittens |
| Our Cats | Kings & Queens, Titles & shows, Parents’ baby book, Kitten gallery |
| The Breed | About Siberians, Colors & patterns, Breed standard |
| FAQ | Direct link |
| Contact | Direct link |
| Footer only | Testimonials, Blog, About |
| Button | “Apply”, jumping to the application form |

Rules:

- Phones and desktops show the same items in the same order. Phones use a full-screen drawer with the groups as expandable rows.
- Every kept page is reachable from the menu or the footer in two taps or fewer.
- The current page is marked in the menu. No label appears twice in the header.
- Nothing is pinned over the content: no floating back-to-top button and no fixed bottom bar.

### Page specs

Each page has one job, and the listed content is the minimum it ships with.

| Page | Job | Must contain |
| --- | --- | --- |
| Home | Say who she is, prove it, and offer two paths: see kittens or apply | One H1 with the business name and “Siberian kittens”. A real hero photo. A trust row: TICA registered with the verify link, health-tested parents, one-year guarantee, raised in-home. Up to three available kittens, or the next expected litter. Adoption in four steps. Meet the parents. One real testimonial with a link to reviews. |
| Available Kittens | Show what can be reserved now | Available kittens first, then waitlist-only, then upcoming litters. Each card: the kitten’s photo, name, sex, color, born date, go-home date, a status label in words, and an Apply button on available kittens. Reserved kittens in current litters show “Reserved” and nothing about the buyer. An empty state that points to the waitlist. Earlier listings stay below, collapsed by litter, with their text in the page. A link to the Kitten gallery. |
| Kitten gallery | Show the track record | Kittens grouped by litter, newest first, shown 24 at a time. At launch it lists the kittens that are still here, as its Wix page does. It holds every kitten once the earlier listings move here from Available Kittens (Chunk 8). No family names. |
| Adoption | Explain the process, then take the application | Two paths as numbered steps: reserve an available kitten, or join the waitlist. A fees table printed from site data. What is included. Policies: no home visits with video calls instead, spay or neuter contract, TICA transfer. The application form at `#apply`. |
| Waitlist | Explain how the list works | Order of selection, selection age, the two-day response window, that passing keeps your place, and the price-review dates. The list itself only in the form she approves (Appendix A). |
| Pickup and delivery | Set expectations for the day | Weekend pickup in Apex by appointment. Carrier required. What goes home with the kitten. Delivery options with what she arranges and what the buyer arranges. |
| Kitten supplies | A checklist a buyer can shop from | Items by category from a data file. The food transition as a week-by-week table. A disclosure line if any link is an affiliate link. |
| How we raise our kittens | Show how kittens are socialized | Week-by-week facts supplied by the owner. A captioned photo gallery. |
| Kings & Queens | Introduce the breeding cats | Sires, active queens, future queens and retired queens from cat records. Each: a real photo, registered and call name, color, origin, titles, health tests. |
| Titles & shows | Prove the show record | A titles table generated from cat records, naming the registry. Captioned show photos. |
| Parents’ baby book | Show the parents as kittens | Each parent’s kitten photo beside the adult photo, captioned by name. |
| About Siberians | Describe the breed honestly | Temperament, size, coat, care, and an allergy section that says no cat is allergen-free. |
| Colors & patterns | A glossary buyers can use at selection | Each term with a one-line definition and a photo of one of her cats: silver, smoke, golden, bimetallic, colorpoint (Neva Masquerade), tabby patterns, torbie, with white. |
| Breed standard | Summarize the TICA standard | Head, body, coat and color points, with a link to TICA’s own page. |
| FAQ | Answer the 22 real questions | Questions grouped by topic from a data file, built with native expand and collapse, with every answer in the page HTML. Fees and ages print from site data. |
| Testimonials | Let families speak | Only quotes she supplies, word for word, with a link to her Google reviews. The section hides itself when there are none. |
| Blog and post | Keep the article and allow more | Posts as Markdown files at `/post/<title>`. Her existing article, from her own text. |
| Contact | A short way to reach her | Name, email and message. Her email link. The note that email is answered mainly on weekends. Social links. No map. |
| About (new) | Tell her story | Who she is, the home the kittens grow up in, and the credentials. It launches from facts already on the site. Her own story and a photo of her with the cats replace that as soon as she sends them. |
| Thank-you (new) | Confirm a form was received | What happens next and when. |
| Not found (new) | Recover a lost visitor | Links to Available Kittens, Adoption and Contact. |

Every page also carries the shared header and a footer with the legal name, email, correct social links, the TICA mark and a copyright year computed at build time.

### Design system

One fluid layout, two typefaces and ten color tokens replace the two fixed layouts and the mix of styles.

#### Principles

1. Photos of her cats carry each page. Decoration never competes with them.
2. Dark for mood, light for reading: a dark header, hero and footer, with long text on a light surface.
3. One of each: one button per role, one card, one heading scale.
4. Body text is never smaller than 16 px and labels never smaller than 14 px.

#### Layout

- Built phone-first and fluid from 360 px to 1920 px. Content is capped at 1120 px wide and reading text at about 68 characters a line.
- Breakpoints at 600, 900 and 1200 px change only the number of columns. Nothing is placed with fixed pixel coordinates.
- Spacing steps: 4, 8, 12, 16, 24, 32, 48, 64 and 96 px.
- Tap targets are at least 44 by 44 px.

#### Type

| Role | Typeface | Size, phone to desktop |
| --- | --- | --- |
| Page title (H1) | Cormorant Garamond 600 | 36 to 64 px |
| Section heading (H2) | Cormorant Garamond 600 | 28 to 40 px |
| Section lead, one line under a heading | Cormorant Garamond 600 | 20 to 24 px |
| Sub-heading (H3) | Jost 600 | 20 to 24 px |
| Body | Jost 400 | 17 to 18 px, line height 1.6 |
| Labels and captions | Jost 500 | 14 to 15 px |

Both faces are open-licensed and are the nearest matches to what the site uses today. They are self-hosted in at most four WOFF2 files.

#### Color

The palette keeps the colors that already read as her brand and drops the magenta and the blue-violet.

| Token | Value | Use |
| --- | --- | --- |
| `ink` | `#0E0C0E` | Text on light surfaces, and the darkest surface |
| `night` | `#15122B` | Hero and footer background |
| `mist` | `#F2F1F4` | Page background |
| `white` | `#FFFFFF` | Cards and form fields |
| `plum` | `#410B3F` | Headings and links on light, primary buttons, and the closing band above the footer |
| `lavender` | `#D8BBDD` | Accents and links on dark, secondary buttons |
| `lilac` | `#BB8FC4` | Decorative rules and icons, on dark surfaces only |
| `slate` | `#414047` | Secondary text and field borders on light |
| `line` | `#D9D5DE` | Card dividers on light, decoration only |
| `green` | `#1F6F43` | The “Available” status |

These are the only text and background pairs allowed. All pass the 4.5 to 1 minimum for body text.

| Text on background | Contrast ratio |
| --- | --- |
| `ink` on `mist` | 17.3 |
| `ink` on `white` | 19.5 |
| `plum` on `mist` | 13.9 |
| `plum` on `white` | 15.6 |
| `slate` on `mist` | 9.1 |
| `slate` on `white` | 10.3 |
| `white` on `plum` | 15.6 |
| `plum` on `lavender` | 9.0 |
| `lavender` on `plum` | 9.0 |
| `mist` on `night` | 16.2 |
| `lavender` on `night` | 10.5 |
| `white` on `green` | 6.2 |

`lilac` and `line` fail as text on light surfaces (2.4 and 1.3 on `mist`) and are never used for words. A status is always written in words, with color as the second signal.

#### Components

| Component | Rule |
| --- | --- |
| Header | Logo, menu and one Apply button. At most 64 px tall on phones. Until her logo file arrives, the logo is the business name set in the display face. |
| Button | Primary is a plum fill with white text. Secondary is a plum outline. One label style everywhere, in sentence case. On a dark surface the fill is lavender with plum text, and the outline is lavender. |
| Kitten card | The photo first at a fixed 4:3 ratio, then name, facts, status label and action. |
| Cat profile | Photo, names, color, origin, titles and health tests, in the same order for every cat. |
| Gallery | Native sideways scroll with snap points and real buttons for arrows. No carousel library. |
| FAQ item | Native expand and collapse. The whole question row is the tap target. |
| Form field | Label above the field, 16 px text, 48 px tall, a visible focus ring, and errors written in words under the field. |
| Footer | Legal name, email, social links, TICA registration in words with its verification link, and a computed year. No hashtags. |

#### Imagery

- Every image of a cat is a photograph of one of her cats. No AI-generated or stock cats.
- The first image in a kitten’s gallery is the kitten.
- Themed illustration is allowed only as background texture in the hero and footer. It never shows characters, emblems or scenes from a book or screen franchise.
- She supplies originals. One prepared copy of each photo is committed, at no more than 2000 px on the long edge and 500 KB. The build produces 480, 960 and 1600 px versions in WebP with a JPEG fallback, and never enlarges a photo. The sized copies are not committed.
- Location and camera data are removed from every photo before it is committed. Photos taken at home can carry the home’s coordinates, and the repo is public. A script prepares each photo, and the checks refuse one that still carries such data.
- Every image sets `width`, `height` and `alt`. Alt text is composed from data fields (“Orion, blue and white male kitten”), so it cannot be a filename. Images below the first screen load lazily.
- Current kittens show up to 8 photos and placed kittens keep up to 3. That holds the repo and the published site inside the 1 GB limits. Review the archive size once a year.
- Images from outside her own Wix media account, such as Wix’s free library, are listed apart in the image manifest and are replaced. Wix licenses its free media for [use within Wix only](https://support.wix.com/en/article/wix-media-adding-free-media-from-wix).

#### Motion, voice and sign-off

- Motion is limited to short hover and focus transitions, and is off when the visitor asks for reduced motion.
- Copy is plain and first-person plural, with sentence-case headings, one spelling of the business name and no hashtags.
- The owner approves Home at 390 px and 1280 px on staging at the end of Chunk 1, before the other templates are built.

### Data model

Every fact that appears in more than one place is stored once in a data file, and pages print it from there without retyping.

| File | Holds | Printed on |
| --- | --- | --- |
| `_config.yml` | Business name (G1), legal name, production address, email, social links, location wording | Every page, the footer and the markup |
| `_data/site.yml` | Ages in weeks, where earlier listings are shown, and the note on upcoming litters. Fees, the response window and price-review dates join them in Chunk 3 | Adoption, Waitlist, FAQ, Pickup, Home |
| `_data/litters.yml` | One record per litter: its id, which is its letter, and its born date or expected month. Sire and queen join once the cat records exist | Available Kittens, Kitten gallery |
| `_data/kittens.yml` | One record per kitten | Available Kittens, Kitten gallery, Home |
| `_data/cats.yml` | Sires and queens: names, role, color, origin, titles, health tests, photos | Kings & Queens, Titles & shows, Parents’ baby book, litter parents |
| `_data/faqs.yml`, `_data/testimonials.yml`, `_data/supplies.yml` | Questions, quotes and the supplies checklist | FAQ, Testimonials, Home, Kitten supplies |
| `_data/nav.yml`, `_data/legacy_urls.yml` | The menu, and all 27 legacy addresses | Header, footer, redirect stubs, the URL check |

#### Kitten record

| Field | Rule |
| --- | --- |
| `name` | Required |
| `litter` | Required, and must match a litter record. Born date and parents come from the litter and are never retyped. |
| `sex` | `male` or `female` |
| `color` | Required |
| `status` | One of the six values below |
| `photos` | A list of files that exist. The first is the kitten. |
| `go_home_on` | Optional. Only for a kitten leaving later than the default, and never earlier than 12 weeks after the born date. |
| `note` | Optional public note, such as personality or collar color |
| `pedigree_url` | Optional link to the kitten’s pedigree |
| `confirm` | Optional question for the owner about the record. It blocks the launch until it is removed |

| Status value | Label on the site | Meaning |
| --- | --- | --- |
| `available` | Available | Open for anyone to reserve |
| `waitlist_only` | Waitlist first | Offered to waitlist families first |
| `awaiting_deposit` | Reservation pending | A family is sending the reservation deposit |
| `reserved` | Reserved | Deposit received |
| `on_hold` | On hold | May stay as a breeding cat |
| `placed` | None; shown in Kitten gallery | Home with its family |

Rules that hold the data together:

- **Derived, never stored.** The go-home date is the born date plus the go-home age in `site.yml`. Age in weeks is computed in the browser, so it is right every day. Counts of available kittens come from the records.
- **Money is whole US dollars stored as integers.** No decimals and no floating-point math. A total is added from its parts in the template.
- **No buyer data, ever.** A record with a field for a buyer’s name or contact fails the build. The town a kitten went to may be stored only if she opts in (Appendix A).
- **Validation fails the build** on a missing required field, an unknown status, a litter, sire or queen that does not resolve, a field the model does not know, a photo that is missing, oversized or changed since its sized copies were made, or a go-home date earlier than 12 weeks after birth. The build does this checking itself, so no page is printed from a record that was not checked.

### Content rules

Her existing text is the starting point: carried over in full, corrected, then approved by her. Long pages become easier to scan through headings and expandable sections, not through cuts.

- **Fact sheet first.** Every conflicting fact in Appendix A gets one confirmed value before the page that prints it is signed off.
- **Not carried over:** family names, the three Wix template questions, hashtag blocks, AI images, working notes, and the empty booking and coming-soon pages.
- **Claims.** “Hypoallergenic” never stands alone (gate G4), but the word stays wherever titles, descriptions and headings use it today, because people search for it. A star rating appears only with a link to its source. Health statements match what she can document.
- **Testimonials** are published word for word, with the family’s permission and the naming style she chooses. None are written or paraphrased for her.
- **One format** for dates (“October 30, 2026”) and one spelling of the business name, both printed from config.
- **Every page** has its own title and description, carried over from the live site at launch. The build fails when one is missing or duplicated.

### Forms

Two forms, the application and the contact form, post to one form service chosen under gate G3, and both tell the sender what happens next.

#### Application form

The form keeps her 22 questions, fixes their wording, and groups them into four short parts on one page.

| Part | Questions |
| --- | --- |
| Your request | Join the waitlist, reserve an available kitten, or undecided. When you would like a kitten. Which kitten, picked from the kittens marked available. |
| About you | First name, last name, email, phone, city and state |
| Your home | Your family. Why a Siberian. Cats owned before. Other pets. Children and their ages. What you expect of the cat’s temperament. Anything else. Your plan if you can no longer keep the cat. Whether you plan to declaw. |
| Your kitten | Number of kittens. Sex preference. Age preference. TICA transfer, with the fee printed from site data. How you heard about her. |

Requirements:

- Labels sit above fields. Text is 16 px or larger, fields are 48 px tall, and phones get one column.
- Each field sets the right input type and autofill hint. Required fields say so in words.
- No field is pre-filled with today’s date. The kitten list comes from the kitten records, so it is never out of date.
- The form asks for city and state, not a street address. The full address is collected at reservation. This is a recommendation for her to confirm.
- “No deposit is required to apply” stays above the button, and a line under it says how the answers are used.
- A hidden trap field and the service’s own filter stop spam. A CAPTCHA is added only if spam gets through.
- On success the applicant lands on the thank-you page. On failure the page keeps every answer, says what went wrong and shows her email address.

#### Contact form

Name, email and message, under the same rules.

#### Delivery and storage (gate G3)

| Option | How it works | Trade-off |
| --- | --- | --- |
| A. A hosted form endpoint, such as Formspree, Web3Forms or Basin | The form posts to the service, which emails her and keeps an archive she can export | Quickest to set up. Free plans cap monthly submissions. Applicant data sits with a third party. |
| B. A Google Apps Script writing to a Google Sheet she owns | The form posts to a small script in her Google account, which adds a row and emails her | No fee, and the sheet doubles as her applicant list. Needs a one-time setup in her account and a developer if it breaks. |
| C. An embedded Google Form or Tally form | The service’s own form shows inside the page | No code. Off-brand, and harder to make comfortable on a phone. |

Option A is the recommended default at launch, with export switched on. Check plan limits and terms on the day it is chosen. Whichever option is chosen:

- Every application reaches her inbox with all answers, and a copy is stored where she can export it.
- Nothing an applicant submits is ever written to the repo.
- On staging, the `staging` flag marks each submission as a test in its subject line.
- Each chunk that touches a form ends with a test submission from a phone.

### SEO and structured data

Search work in this build is preservation and hygiene: keep every address, describe every page, and promise no rich result that Google has stopped showing.

| Item | Rule |
| --- | --- |
| Addresses | As in the URL plan. Every page carries a canonical tag naming the `www` production address. |
| Titles and descriptions | Carried over unchanged from the live site at launch. Fresh ones are written only where they are broken or missing: Waitlist, Blog and Kittens. Available Kittens carries a stand-in until its Wix description has been read. |
| Headings | Exactly one H1 per page and no skipped levels. This is an accessibility rule, not a ranking one. |
| Sitemap and robots | Generated by `jekyll-sitemap`. `robots.txt` names the sitemap. Stubs, `/thanks` and staging are excluded. |
| Verification tags | The Google, Bing and Facebook domain-verification tags on the current site are copied into the new pages, so access survives cutover |
| Sharing | Open Graph tags on every page, with a self-hosted 1200 by 630 share image |
| Structured data kept | The `WebSite` and `LocalBusiness` blocks the site has today, with the name from G1, Apex NC and her social links. They arrive with Home in Chunk 1. The Wix block that described a search box is not carried over: the new site has no search page, and Google stopped showing that box in November 2024. |
| Structured data added | `Article` on blog posts. Nothing else in this build. |
| Structured data not added | Review stars, FAQ markup for rich results, and `Offer` markup for kittens while no price is public |
| Phone, hours and street address | In markup only if they are published on the page under G4 |
| Baseline | Before cutover, export 16 months of Search Console data: pages, queries, clicks and linking sites. Compare weekly for eight weeks after cutover. |

### Acceptance criteria and checks

The build is accepted on numbers, and a script checks each number on every pull request.

| Area | Criterion | Checked by |
| --- | --- | --- |
| URLs | All 27 legacy addresses answer on staging: kept pages with status 200, retired ones with a redirect to the address in the URL plan | A script that reads `_data/legacy_urls.yml` |
| Ranking parity | On every rebuilt page the title, description, canonical address and H1 match the page’s baseline, and its business markup is still there. A difference passes only when the baseline lists it with its reason. | A script comparing the build with the page’s file in site-backup/baseline/. A rebuilt page with no such file fails. |
| Text parity | Every rebuilt page keeps at least 90% of the distinct words in its baseline text, not counting content listed as not carried over | The same script |
| Indexing | No kept page carries `noindex` in a production build, and a production build fails if the staging flag is on | The build, and the URL script after cutover |
| Links | No broken internal link or image, and every kept page linked from the menu or the footer | The URL script on the built site, and the build itself for the menu |
| Data | Every kitten, litter and cat record passes the Data model rules | The build itself, which stops on a record that breaks a rule |
| Layout | No sideways scroll at 360, 390, 768, 1024, 1280, 1440 and 1920 px on any page | A headless-browser script comparing page width to window width. A page that folds content away is measured again with everything unfolded |
| Text size | No body text under 16 px and no label under 14 px. Tap targets are at least 44 by 44 px, and the phone header is at most 64 px tall. | The same script |
| Accessibility | No WCAG 2.1 AA failure on any page | axe-core on every page at 390 and 1280 px, in the same script |
| Speed | Lighthouse on a simulated phone, for Home, Available Kittens and Adoption: performance 90 or higher, accessibility and SEO 95 or higher, largest paint within 2.5 s, layout shift 0.1 or lower | Lighthouse in the workflow |
| Weight | Home transfers 1 MB or less on first load. Available Kittens transfers 1.5 MB or less before its collapsed listings are opened. JavaScript totals 50 KB or less across the site. | Lighthouse budgets |
| Markup | One H1 per page, alt text on every image that is not a filename, a unique title and description | An HTML check script |
| Privacy | No family name or applicant field in any data file, and no secret in the repo | The build, which refuses any field for a person. The privacy check on every committed file, the photo check, and a secret scan |
| Forms | The application and the contact form submit from a phone and arrive in her inbox, and a failed send keeps the answers | A manual test on staging |
| Owner review | She has opened every page on her own phone and signed off the fact sheet | Manual |
| Open items | No fact still marked for confirmation and no placeholder photo remains in a production build | The build |

Each pull request lists which checks ran and which results were manual, with “verified by execution” and “verified by inspection” reported separately.

## Part 3: Build plan

The site is built on GitHub Pages in nine chunks, each one pull request that must pass its checks before the next begins. Chunk 0, Chunk 1 and the page templates can start today. Only sign-off and launch wait on the owner.

### How the work runs

| Role | Does |
| --- | --- |
| Builder (Claude or Clara) | Writes each chunk on its own branch and opens one pull request |
| Darren | Reviews and merges each pull request, and relays questions to the owner |
| Owner | Answers the gates, sends photos and text, and signs off on staging |

- **Branches.** One branch per chunk, named `chunk-0-foundations` through `chunk-8-improvements`, each merged into `main`.
- **Merging.** Use “Squash and merge” for every chunk, so `main` holds one commit per chunk and any chunk can be reverted alone.
- **Staging.** Until cutover, `main` deploys to the staging address with the staging flag on. A merge is the staging release.
- **Pull request report.** Each one states what is in the pull request and what is out of scope, the check counts as `N new | M relevant | K total`, what was verified by running it and what by reading it, and which owner inputs are still open.
- **No push access.** A builder who cannot push delivers each chunk as a complete repository archive, never a diff.
- **Placeholders.** A fact awaiting her answer is listed under `confirm`, with the question: in `_config.yml`, in `_data/site.yml`, in a page’s front matter or on its data record, and a photo slot awaiting an original shows a labeled placeholder. A production build fails while either remains.
- **Wix snapshot.** The snapshot of the Wix site is private, because its pages name buyers. The chunk that rebuilds a page commits that page’s title, description, canonical address, H1 and text, read by a person first and without those names. The file goes into site-backup/baseline/, and the parity check fails for a rebuilt page that has none.

### Setup before Chunk 0

Three settings, one lockfile and two requests come first, and none of them waits on the owner’s decisions.

- [x] In the repo’s Pages settings, set the source to GitHub Actions
- [ ] Protect `main`: changes arrive by pull request, and the check named Build and check must pass before merging
- [x] Give the builder a way to push: add the repo to the Claude GitHub App’s repository list for `etailinsights-dp-agents`
- [x] Create `Gemfile.lock` and commit it. The workflows stop without it.
- [ ] Ask the owner for Search Console access and the domain’s registrar login
- [ ] Send the owner the homework checklist in Appendix A

### Repo layout

```text
_config.yml             the business name and place, the live address, the post address pattern
_config.staging.yml     the three settings that differ on staging
Gemfile, Gemfile.lock   Jekyll 4.4.1 on Ruby 3.3.14, every gem pinned
package.json            Lighthouse and axe-core, for the checks only, pinned in package-lock.json
_data/                  legacy_urls, nav, statuses, brand_images, spike, litters, kittens, site,
                        preview_samples. Later: cats, faqs, testimonials, supplies
_layouts/               default, redirect, placeholder, preview-map, preview-parts, spike.
                        Later: page, post
_includes/              head, structured-data, header, footer, wordmark, photo-slot, kitten-card,
                        status-label, gallery, form-field, preview-banner, photo, litter-facts. Later: cat-profile
_plugins/               legacy_redirects, build_guards, kitten_data (the data rules), spike_fixtures, winterfell
_posts/                 the blog article
pages/                  one file per page, each with its permalink. Home and the two kitten pages so far
assets/                 css, js, the two fonts with their licenses, the share image and icons. Her photos: photos/
scripts/                build.sh, check_privacy, check_urls, check_html, check_parity, check_layout,
                        check_speed, launch_report, snapshot_site, page_facts, site_config,
                        ghpages_emulator, build_fonts, build_brand_images, build_photos, post_report.sh
                        The data rules run inside the build
tests/                  tests for the build and for every script
.github/workflows/      checks.yml, deploy.yml, snapshot.yml
.github/actions/setup/  the tool versions the workflows install
site-backup/            baseline/ holds what each rebuilt Wix page said. The first backup sits
                        beside it. The full snapshot is private and never committed
SPEC.md                 this document
README.md               run it, set up the repo, edit data, add a kitten, add a post, hand over
```

### Build chunks

The build runs as eight chunks to launch, each one pull request that passes the checks before the next begins. A ninth covers improvements once the rankings have settled.

| Chunk | Delivers | Needs first |
| --- | --- | --- |
| 0. Foundations | A fresh backup of all 27 addresses with their images. An SEO snapshot of each: title, description, canonical, headings, text and links. The Search Console baseline, with every address that has clicks or links added to the legacy list. A staging spike that proves the URL rules, trailing-slash forms included, with the results recorded for the hosting review. | G6, Search Console access |
| 1. Scaffold and Home | The Jekyll project, config, design tokens, header, footer, the shared parts, and Home with its business markup, with the checks running | G5 for the hero photo |
| 2. Kittens | Data files and validation, Available Kittens, the Kitten gallery, and the editing workflow | G2, kitten photos |
| 3. Adoption | Adoption, Waitlist, the application form and the thank-you page | G3 |
| 4. Our cats | Kings & Queens, Titles & shows, Parents’ baby book and Testimonials | Cat photos and facts |
| 5. Content pages | The three breed pages, Supplies, Pickup, How we raise our kittens, FAQ, Contact, Blog and its post, About | G4, and her text for the kitten-raising page |
| 6. Redirects and search | The not-found page, trailing-slash stubs if the site stays on GitHub Pages, sitemap, robots.txt, feed, Article markup on the post, and a full check run | Nothing new |
| 7. Launch | Owner review on staging, fact-sheet sign-off, cutover, and weekly follow-up for eight weeks | G1, domain access |
| 8. Improvements | One measured change at a time: fresh titles and descriptions, old listings moved to the Kitten gallery (one setting, once both baselines record the move), long pages tightened | Four stable weeks after launch |

### Chunk 0: Foundations

Chunk 0 captures everything worth keeping from Wix and proves the address rules on GitHub Pages before any page is designed.

- [ ] Re-run the backup from the sitemap: all 27 addresses in the desktop and the phone layout, with a manifest of every image. The backup names buyers, so it is stored privately and never committed. The image files are stored with it.
- [ ] Write the SEO snapshot for each address: status, title, description, canonical, headings, body text, internal links and structured data. It is part of the private backup.
- [x] Create `_data/legacy_urls.yml` with the 27 addresses and what each becomes.
- [ ] Export Search Console data once access arrives: pages, queries, clicks and links for 16 months. Add any address with clicks or links to the legacy list.
- [x] Set up the Jekyll skeleton, the `Gemfile`, and the `checks.yml`, `deploy.yml` and `snapshot.yml` workflows, and publish a staging site with `noindex`, the Preview banner and a preview map of every address.
- [x] Run the address spike on staging. Until its page is built, each kept address answers with a labeled placeholder, each retired address answers with its stub, and six test pages under `/spike/` show how the host maps an address to a file. Request each as written, with a trailing slash and with `.html`.
- [x] Record the spike results in the pull request, switch any failing parent to folder-style, and note what the hosting review needs to know.

Done when:

- The backup and the snapshot cover 27 of 27 addresses.
- The spike table shows a status for every form of every test address, and each kept address answers with 200.
- The deploy workflow passes and staging shows the banner.

#### Status on 26 December 2026

Chunk 0 was merged on 26 December 2026 as pull request 3, and the preview is live at the staging address. Its address test ran on GitHub Pages the same day. Two results still wait on a step outside the code: a private home for the backup, and the owner’s Search Console access.

| Part | State |
| --- | --- |
| Address list, redirect stubs, preview placeholders, preview map, build guards | Built and merged |
| Privacy check, URL check, launch report, snapshot script | Built and tested. The privacy check and the URL check run before and after every build |
| Workflows | The checks ran green on pull request 3, and the deploy published the preview on 26 December 2026. The snapshot fetch ran once on a GitHub runner |
| `Gemfile.lock` | Committed |
| Backup and SEO snapshot of the 27 addresses | Fetched on 26 December 2026: 27 of 27 addresses answered in both layouts. The copy is a workflow artifact that expires on 27 December, so it still needs a private, lasting home |
| Address test on GitHub Pages | Run on 26 December 2026 against the published preview. All 27 listed addresses answer as planned. A page and a folder of the same name both answer, so no folder-style fallback is needed. The trailing-slash form of a kept page answers 404, and the `.html` form answers 200. The full table is in the report on [pull request 3](https://github.com/etailinsights-dp-agents/winterfell-kittens/pull/3) |
| Search Console export | Waits on the owner’s access |

### Chunk 1: Scaffold and Home

Chunk 1 turns the design system into working templates and ships Home, the page the owner approves the look on.

- [x] Write `_config.yml` and `_config.staging.yml`, with the permalink rules and the single business name.
- [x] Build the head include: title, description, canonical, sharing tags, verification tags, and `noindex` when the staging flag is on.
- [x] Build the header and its drawer menu from `_data/nav.yml`, and the footer.
- [x] Turn the color, type and spacing tokens into CSS, and self-host the two typefaces.
- [x] Build the shared parts: button, card, status label, gallery and form field.
- [x] Build Home with its current title, description and text, corrected only, with labeled placeholders where photos are still to come.
- [x] Wire the checks into `checks.yml`: build, markup, layout widths, text size, accessibility, links, speed budgets, and parity for Home.

Done when:

- Home passes every check at all seven widths.
- The owner has approved Home at 390 px and 1280 px on staging.

Needs a hero photo under G5. The build can proceed on a placeholder, but her approval waits for the real photo.

#### Status on 26 December 2026

Chunk 1 is in pull request 4 on the branch `chunk-1-scaffold-home`, and its check passes on GitHub. Two things wait on the owner: her approval of Home at 390 px and 1280 px, and the photos for its two photo slots.

| Part | State |
| --- | --- |
| Design tokens, the two typefaces, header, drawer menu, footer | Built. The fonts weigh 40 KB together and are served from the site itself |
| Shared parts: button, kitten card, status label, gallery, form field, photo slot | Built, and shown on the preview’s parts page |
| Home | Built with the Wix page’s title, description and text. The parity check finds 99% of its 282 distinct words kept, the one loss being a grammar fix |
| Business markup and ownership tags | The markup is on Home and the tags are on every page, all printed from `_config.yml` |
| Checks on GitHub | 288 tests pass. All 27 preview pages pass at seven widths in Chrome, and axe-core finds no WCAG 2.1 A or AA failure. Lighthouse on Home scores 100 for performance, accessibility and SEO, with the largest paint at 0.9 s and 54 KB transferred |
| Phone layout of the Wix home page | Not compared yet. Home’s baseline was read from the desktop layout, and the phone layout is in the private snapshot |
| Hero photo and nursery photo | Wait on gate G5. Labeled slots stand in, and they block a production build |
| Owner approval of Home | Waits on the merge, which publishes Home to the preview |

### Chunk 2: Kittens

Chunk 2 moves every listing into data and rebuilds the two kitten pages without losing a word that ranks.

- [x] Seed `litters.yml` and `kittens.yml` from the Wix pages Available Kittens and Kittens: names, sex, color, born dates and status, with no family names.
- [x] Check every record against the Data model rules inside the build, in `_plugins/kitten_data.rb`.
- [ ] Map each kitten’s photos, with a real photo of the kitten first and the character portraits left out. This waits on her originals or on the private snapshot.
- [x] Build Available Kittens: available kittens first, upcoming litters next, and earlier listings collapsed by litter with their text in the page.
- [x] Build the Kitten gallery at `/kittens`, with the kittens that are still here. They are the ones its Wix page lists today.
- [x] Add the image step that produces the three sizes, and the script that shows each kitten’s age.
- [x] Set up the editing route: one data file, with “add a kitten” documented in the README. Gate G2 can replace it with a form-style editor.

Done when:

- Validation passes and no family name exists anywhere in the repo.
- Both pages pass text parity against their snapshots.
- Available Kittens meets its weight budget.

Needs G2. Until she decides, editing one data file as the README describes is the default.

#### Status on 26 December 2026

Chunk 2 is in pull request 5 on the branch `chunk-2-kittens`, and its check passes on GitHub. Six answers and the kitten photos wait on the owner.

| Part | State |
| --- | --- |
| Records | 115 kittens in 31 litters, read from the Wix page on 26 December 2026. 2 are available, 15 are reserved and still here, and 98 are home. No record holds a buyer |
| Data rules | Enforced by the build. A record that breaks one stops the build and is named. 35 rules are each shown to fire by a test |
| Available Kittens | Built, with the Wix title. The parity check finds 99% of the Wix page’s 636 distinct words kept. The three that are gone come from reworded sentences |
| Kitten gallery | Built, with the Wix title and the 17 kittens that are still here. All 59 distinct words of its Wix page are kept |
| Weight | Available Kittens transfers 61 KB against a limit of 1,500 KB. The Wix page loads 8.3 MB of page data |
| Photo step | Built, and tested with made-up photos. None of her photos is in the repo yet |
| Kitten photos | The 17 kittens that are still here each show a labeled slot. They wait on her originals (gate G5) or on the private snapshot |
| Description of Available Kittens | Not captured: the Wix page’s source could not be read. The page carries a stand-in, and a production build stops until the Wix description is in |
| Owner’s answers | Valentina, Laima’s color, the birth year of litter E.2, the litter letters worked out from names, and the two ages (Appendix A) |
| Checks on GitHub | 415 tests pass. All 27 preview pages pass at seven widths in Chrome, Available Kittens also with every earlier litter unfolded, and axe-core finds no WCAG 2.1 A or AA failure. Lighthouse on Available Kittens scores 100 for performance, accessibility and SEO, with the largest paint at 0.9 s |

### Chunk 3: Adoption

Chunk 3 rebuilds the path from interest to application and proves that a form sent from a phone arrives.

- [ ] Add fees and policy numbers to `site.yml`, beside the ages, each listed under `confirm` until the fact sheet is signed.
- [ ] Build Adoption with its current text and a fees table printed from site data.
- [ ] Build Waitlist with its current text.
- [ ] Build the application form: 22 questions in four parts, with the kitten list drawn from the records.
- [ ] Connect both forms to the service chosen under G3, with test marking on staging.
- [ ] Build the thank-you page and the failed-send path that keeps the answers.
- [ ] Send a test application and a test message from a phone, and record the result in the pull request.

Done when:

- Both pages pass text parity.
- A test application and a test message arrive where G3 says they should.

Needs G3. Until she decides, the forms post to a test inbox and the chunk stays open.

### Chunk 4: Our cats

Chunk 4 moves the 16 breeding cats into data and builds the pages that draw on them.

- [ ] Seed `cats.yml` from Kings & Queens and Titles & shows: names, role, color, origin, titles and published health notes.
- [ ] Build Kings & Queens, Titles & shows and Parents’ baby book from those records.
- [ ] Replace any cat image that is not a photograph of her cat with a labeled placeholder, and list each one for her.
- [ ] Build Testimonials from its data file, hidden while the file is empty.

Done when:

- All four pages pass text parity.
- Every cat has exactly one role, and no AI image of a cat remains.

Needs her photos, which cat each baby photo shows, and the status of the two cats on the fact sheet.

### Chunk 5: Content pages

Chunk 5 carries over the remaining pages in full and adds About.

- [ ] Build About Siberians, Colors & patterns and Breed standard with their current text.
- [ ] Build Kitten supplies from a data file, with the food transition as a table.
- [ ] Build Pickup and delivery, and How we raise our kittens at its current address.
- [ ] Build the FAQ from `faqs.yml`: the 22 real questions, with fees and ages printed from site data.
- [ ] Build Contact with the short form, her email, the response note and correct social links.
- [ ] Build the Blog index, move the article into `_posts/` with its slug matched to the live address, and set the feed path.
- [ ] Build About from facts already on the site.

Done when:

- Every kept page in this chunk passes text parity.
- The article answers at its exact address and the feed at `/blog-feed.xml`.

Needs G4 and her text for How we raise our kittens. Her own story for About can follow.

### Chunk 6: Redirects and search

Chunk 6 finishes the plumbing that protects the rankings and runs every check across the whole site.

- [ ] Build the not-found page with its one retry without a trailing slash.
- [ ] If the site stays on GitHub Pages, build a forwarding stub for the trailing-slash form of each kept address, and let the URL check accept it.
- [ ] Add the sitemap, `robots.txt` and `Article` markup on the post. Each page’s carried-over business markup arrives with the page, starting with Home in Chunk 1.
- [ ] Run `check_urls` over all 27 addresses and `check_parity` over all 19 kept pages.
- [ ] Complete the README: run the site locally, edit data, add a kitten, add a post, hand the site over.

Done when:

- `check_urls` passes 27 of 27 on staging and `check_parity` passes 19 of 19.
- Every row of the acceptance table that a script can check passes.

### Chunks 7 and 8: Launch and improvements

Chunk 7 puts the site in front of the owner and then moves the domain. Chunk 8 begins four stable weeks later.

- [ ] The owner opens every page on staging on her own phone and lists her changes.
- [ ] The fact sheet is signed, and every `confirm` mark and placeholder photo is gone.
- [ ] The hosting review reads the Chunk 0 results and either confirms GitHub Pages or names another host.
- [ ] The cutover checklist below is worked through in order.
- [ ] Search Console is checked weekly for eight weeks.

Chunk 8 starts only once the weekly numbers have held for four weeks. It makes one change per pull request, in the order set under Ranking protection.

### Cutover checklist

Cutover starts only when every box under Before is ticked, and the Wix plan stays active for 30 days afterward as the rollback.

**Before**

- [ ] Chunks 0 to 6 are merged and every automated check passes on staging
- [ ] The owner has signed off staging and the fact sheet
- [ ] The Search Console baseline is exported
- [ ] A full backup of the Wix site, with original photos, is stored outside Wix
- [ ] The kitten and litter records are brought up to date with the Wix pages in the week of the cutover, and the baselines of the two kitten pages are read again
- [ ] The domain’s registrar and DNS login are confirmed, and any email records on the domain are noted
- [ ] The cutover date avoids her busiest season for enquiries
- [ ] The DNS time-to-live is lowered at least a week ahead

**Cutover**

- [ ] Production config is live: `url` set, `baseurl` empty and `staging` off
- [ ] The custom domain `www.winterfellsiberiankittens.com` is verified and saved in the repo’s Pages settings before any DNS change
- [ ] DNS for `www` and the bare domain points at GitHub Pages as its custom-domain guide describes, and HTTPS is enforced once the certificate is issued
- [ ] The URL script passes against production for all 27 addresses
- [ ] The new sitemap is submitted in Search Console, and the Google, Bing and Facebook verifications still hold
- [ ] A test application and a test contact message sent from a phone both arrive

**After**

- [ ] Weekly for eight weeks, clicks, impressions, indexed pages and not-found errors are compared with the baseline, page by page
- [ ] If search clicks fall a quarter or more below the baseline for two weeks running with no seasonal cause, the cause is fixed or, inside the 30 days, DNS is pointed back at Wix
- [ ] After 30 clean days the Wix plan is downgraded, and the domain registration stays renewed wherever it lives

## Appendix A: Owner fact sheet and open questions

Each fact below is printed from one stored value, so each needs one confirmed answer from the owner.

| Fact | On the site today | Proposed single value |
| --- | --- | --- |
| Business name | Five spellings | Decided under G1 |
| Legal name | Winterfell Siberians LLC, in the footer | Confirm |
| Location | “Raleigh, NC” in the header. “Apex, NC” on Contact, in the FAQ and in the markup. | “Apex, NC (Raleigh area)” |
| Selection age | About 5 weeks, 5 to 7 weeks, 6 weeks or more, and “around 6 weeks” | One number |
| Go-home age | 12 to 14 weeks, and “three months” | 12 weeks minimum |
| Waitlist fee | $200 per kitten, non-refundable, applied to the price | Confirm |
| Reservation deposit | $600, or $700 for families who paid the waitlist fee before 11 July 2026 | Confirm, and whether the $700 rule still needs to be public |
| TICA transfer fee | $60, after spay or neuter | Confirm |
| Price | Not published | A range, under G4 |
| Color premiums | Smoke, dominant blue eyes and red females carry a premium of an unstated amount | Publish the amounts or drop the mention |
| Payment | Zelle for deposits, cash at pickup | Confirm |
| Health guarantee | One year, against fatal genetic defects, with a replacement kitten | Confirm the exact terms |
| Vaccines and vet care | Two FVRCP vaccines at about 7 and 11 weeks, deworming and a wellness check | Confirm |
| Microchip | The supplies page leaves it to the buyer. One current listing says “microchipped”. | Which is standard |
| Insurance | 30 days of Trupanion cover | Confirm |
| Home visits | None, with video calls offered instead | Confirm |
| Delivery | A flight courier from RDU, and two ground transport services named | What she arranges herself |
| Response time | Email is answered mainly on weekends | Confirm |
| Facebook group | “Over 100” adopter families | Current number |
| Queen XTRA | Shown as both active and retired | Which |
| Sire Lord Stark | “Still growing up”, with a photo to be updated | Current status and photo |
| TikTok | The icon opens Wix’s account | Her handle, or remove it |
| “5 Star Ratings” | No source shown | A link to the reviews, or remove it |

Open questions beyond the six gates:

1. Is there a Search Console property for the site, and can the maintainer be added to it? This is the most useful single input: it shows which pages and searches carry her rankings.
2. Where is the domain registered, who can edit its DNS, and does any email address use the domain?
3. Does she run ads or want visit statistics? Nothing is added unless she does.
4. Are the shop links on the supplies page affiliate links? If so, the page needs a disclosure line.
5. Should the waitlist itself be public, and if so in what form without family names?
6. Does she have the blog article and her original photos outside Wix?
7. Should phones keep a call button, as the current phone layout has?
8. Which testimonials may be published, and how should families be named?
9. May a placed kitten show the town it went to, without the family’s name? That keeps place names on the page, which can bring in local searches.
10. When is her busiest season for enquiries? Cutover is planned outside it.
11. Is Valentina, who is on the Wix page Kittens with a color and nothing else, a kitten to list? If so, what are her sex, birth date and status?
12. Which is Laima’s color: Blue Smoke Mitted Neva Masquerade, as on Available Kittens, or Blue Silver Lynx Point with White, as on Kittens?
13. Was litter E.2 born on February 6, 2026? The Wix page says 2025, with a go-home date in May 2026.
14. The Wix page prints no litter letter for the 2025 kittens, or for Helaena Targaryen and Harwin. Are they litters N to Z and H.2, as their names suggest, or should those litters be shown by birth date only?
15. What is the description of the Available Kittens page in the Wix editor, under the page’s SEO settings? It could not be read from outside.

Owner homework, in the order the build needs it:

- [ ] Answers to the six gates
- [ ] Search Console access for the maintainer, and the domain’s registrar and DNS login
- [ ] Original photos: a hero photo, each current kitten, each sire and queen as an adult and as a kitten, and show photos
- [ ] The fact sheet above, confirmed line by line
- [ ] Her own story and a photo of her with the cats, for the About page
- [ ] How she raises the kittens week by week, for the kitten-raising page
- [ ] The testimonials she has permission to publish
- [ ] The text of her blog article, if she has it outside Wix

## Appendix B: Evidence and sources

The measurements below are single runs from 26 December 2026 in desktop Chrome. They show scale, not lab precision.

| Measure | Value | Where |
| --- | --- | --- |
| Window and page width | 1355 px window, 1474 px page | Home and Available Kittens, desktop |
| Home headline position | Left edge at -81 px | Home, desktop |
| Phone layout width | Fixed at 320 px | Every page checked, phone layout |
| Text under 14 px | 92% of characters, with 52% at 10 px | Home, phone layout |
| Text under 14 px | 76% of characters | Available Kittens, phone layout |
| Font families, text sizes, text colors | 5, 10 and 10 | Home, desktop |
| Menu links | 18 on desktop, 9 on the phone | Site-wide |
| Listings | 116: 115 kittens by name and one litter of three without names. 2 are available | Available Kittens |
| Page height | 77,627 px on desktop, 46,206 px in the phone layout | Available Kittens |
| Page elements | About 10,900 | Available Kittens |
| Page data request | 8.3 MB uncompressed | Available Kittens |
| Time until the page is ready | 7.4 s, with first paint at 0.2 s | Available Kittens, desktop |
| Home load | 1.3 s, 161 requests, 1.7 MB transferred | Home, desktop |
| “Available” label contrast | 1.18 to 1 | Available Kittens |
| Application form | Starts 2,013 px down a 4,305 px page, with 26 controls | Adoption, phone layout |
| H1 headings | None on 7 pages, two on Home, three on Kittens | 12 backed-up pages |
| Image alt text | 11 filenames and 2 empty, of 20 images | Home |
| Live addresses | 23 pages, 1 post and 3 litter pages | Live sitemaps |

Not verified:

- Whether any trailing-slash form of a kept address has clicks or links. GitHub Pages answers those forms with 404, as the address test on 26 December 2026 showed.
- A physical phone and real-device load times. The description and any business markup of the Wix page Available Kittens, whose page source could not be read.
- Two of the three `/litter/` pages, which were not read.
- Search Console data, which needs the owner’s access.

Sources:

- [Live sitemap index](https://www.winterfellsiberiankittens.com/sitemap.xml), fetched 26 December 2026
- [Google: Changing your hosting](https://developers.google.com/search/docs/crawling-indexing/site-move-no-url-changes)
- [Google: How to move a site](https://developers.google.com/search/docs/crawling-indexing/site-move-with-url-changes)
- [Google: Redirects and Google Search](https://developers.google.com/search/docs/crawling-indexing/301-redirects)
- [Google: SEO Starter Guide](https://developers.google.com/search/docs/fundamentals/seo-starter-guide)
- [Google: FAQ structured data](https://developers.google.com/search/docs/appearance/structured-data/faqpage)
- [Google Search Central: Making review rich results more helpful](https://developers.google.com/search/blog/2019/09/making-review-rich-results-more-helpful), 16 September 2019
- [Search Engine Land: Multiple H1s won’t get in the way of your SEO, Google says](https://searchengineland.com/?p=322909)
- [GitHub Docs: GitHub Pages limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)
- [GitHub Docs: Managing a custom domain for your GitHub Pages site](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site)
- [Cloudflare: Redirects](https://developers.cloudflare.com/pages/configuration/redirects/) and [Netlify: Redirects](https://docs.netlify.com/routing/redirects/), for server-side 301 support
- [Google: Search technical requirements](https://developers.google.com/search/docs/essentials/technical)
- [Google: JavaScript SEO basics](https://developers.google.com/search/docs/crawling-indexing/javascript/javascript-seo-basics)
- [Google: Mobile-first indexing best practices](https://developers.google.com/search/docs/crawling-indexing/mobile/mobile-sites-mobile-first-indexing)
- [Google: Understanding page experience in Search results](https://developers.google.com/search/docs/appearance/page-experience)
- [Search Engine Journal: Does the CMS matter for search rankings?](https://www.searchenginejournal.com/does-the-cms-matter-for-search-rankings/457580/), 13 July 2022, reporting John Mueller in Google’s Ask Googlebot series
- [Search Engine Roundtable: Google’s John Mueller on best CMSs for SEO](https://www.seroundtable.com/google-best-cms-for-seo-40329.html), 28 October 2025
- [Wix: SEO features](https://wix.com/seo/features)
- [Google Search Central: Farewell, sitelinks search box](https://developers.google.com/search/blog/2024/10/sitelinks-search-box), 21 October 2024
- [Address test on GitHub Pages](https://github.com/etailinsights-dp-agents/winterfell-kittens/pull/3), the published-site report on pull request 3, 26 December 2026
- The repo backup in `site-backup/`, captured 26 December 2026
