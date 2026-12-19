# Quarterly vendor update: runbook

Runs on the first day of each quarter (1 January, 1 April, 1 July, 1 October; docs/newsletter.md, 2026-12-17). The edition key is the quarter **covered**, `YYYY-Qn`: the run on 2027-01-01 is edition `2026-Q4`, and its issue goes out in January 2027 as "Project Management Software: January 2027". Outputs: vendor spec updates via PR, the newsletter candidates, and two HubSpot drafts (email and blog article). Nothing is sent or published by Claude.

Adapted from the monitoring-landscaping repo's `docs/monthly-update.md` (read-only reference). Differences: quarterly editions; tags are **Segment** and **Type** instead of Asset and Type; vendor email newsletters are paused; no digest email; the picks page does not exist yet (step 6 uses a picks file); a 50-item shortlist by category quota before Johannes's review; the blog shows only that shortlist, the rest goes to a back-up file; the welcome email is refreshed from each issue.

## Research window (continuous flow)

Each run covers everything since the previous run, with one day of overlap: the window starts on the previous run's end date and ends on the day of this run, both included. The first edition, `2026-Q4`, starts on 2026-10-01 (first day of its quarter).

- Every run is recorded in `newsletters/runs.json` (`edition`, `from`, `to`; after the candidates step `final` and the items left out). The start comes from this record, never from the calendar, so a late or repeated run loses nothing.
- `python3 scripts/updates.py window --quarter <YYYY-Qn>` prints the window and records it on first use. While the edition is open, the end follows the run date; `candidates` closes it. `--to <YYYY-MM-DD>` moves the end of a closed window.
- **No repeats.** `candidates` leaves out items offered in an earlier edition and items whose link appears in the previous issue's published blog article ("Project Management Software Q<n> YYYY" in the blog "Bring your data to life", read via the HubSpot API). Items of the same vendor with a similar headline are printed as `check (similar item …)`; to drop one, set its status to `skip` with `updates.py review` and rerun. The first edition has no previous issue and skips this check.

## Milestones: resuming a run

Research can be split over several sessions (e.g. a test run in December). Each session ends with `python3 scripts/updates.py milestone --quarter <YYYY-Qn> [--manual-until <YYYY-MM-DD>] [--test] [--note "..."]`. It records, per vendor and channel (website, LinkedIn, release notes read by hand), the span checked and a status (`ok`, `partial`, `gap` = LinkedIn showed only newer posts, `failed`, `none`) in `newsletters/runs.json`, and writes `newsletters/<YYYY-Qn>.progress.md`. `python3 scripts/updates.py resume --quarter <YYYY-Qn>` prints where the next session starts and the fetch commands for it. A vendor added since the last milestone starts at the beginning of the window.

## Sources

| Source | How | Limits |
|---|---|---|
| Websites | `updates.py fetch` reads the listing pages in `data/sources.yaml` (`news`: newsroom, press, what's new, changelog, blog) and the new articles they link to | Article dates come from page metadata; some pages have none. Undated links on a vendor's first fetch are stored as baseline |
| LinkedIn | Same script, public company page (logged-out view), slug as linked from the vendor's homepage | Only the latest ~10 posts are visible, so a quarter always has a `gap`: check older posts by hand or accept the gap. LinkedIn sometimes answers 999 (rate limit) |
| Release notes on one page | `sources.yaml` `manual`, listed by `updates.py manual`; read by hand, items added with `updates.py add --source manual` | No per-item links; cite the page (or its anchor) |
| Other public sources | Found by web search (investor relations, SEC filings, trade press quoting the vendor); added with `updates.py add --source web` | Vendor-owned or regulatory sources only for facts; trade press only to find them |
| Vendor newsletters | Paused (2026-12-17); `--source newsletter` exists for when they start | — |

All items land in the ledger `data/updates.jsonl`. Every item keeps its source link; nothing enters the ledger, a spec or the newsletter without one.

## Steps

1. **Window.** `python3 scripts/updates.py window --quarter <YYYY-Qn>` → `{"from": …, "to": …}`. If the edition already has a milestone, run `resume` instead and use its start dates and commands.
2. **Fetch.** `python3 scripts/updates.py fetch --since <from>` (about 15 minutes for 30 vendors; items already in the ledger are not added twice). Check `data/fetch-report.json` for failed sources and fix `data/sources.yaml` if a listing page moved (check the vendor's homepage; add `--baseline-undated` for the first fetch of a changed listing).
3. **By hand.** `python3 scripts/updates.py manual --quarter <YYYY-Qn>` lists the single-page release notes. Read each for the window and add what is worth noting: `python3 scripts/updates.py add --vendor <slug> --source manual --date <YYYY-MM-DD> --title "<headline>" --url <page>`. Also search the web once per vendor for "<vendor> announces" in the window (results, acquisitions, major launches) and add vendor-owned sources the listings missed.
4. **Review.** `python3 scripts/updates.py list --quarter <YYYY-Qn>` and write `decisions.json`, one entry per id. Then `python3 scripts/updates.py review decisions.json`.
   - `status`: **highlight** (product or feature launch, AI capability, pricing or packaging change, partnership, customer win, funding, results, M&A, certification), **minor** (webinars, case studies, smaller improvements, events, articles, awards, hiring), **skip** (job posts, greetings, posts by employees rather than the vendor, duplicates, anything not about the vendor's PM product or company).
   - `user_facing`: `true` or `false`, the **hard filter** (Johannes, 2026-12-19): does the change or news affect customers and users directly? Thought leadership articles, internal operational shifts and similar are `false`, however interesting. Only `true` items can reach the shortlist.
   - `summary`: max. 20 words, English, our own words (used in the vendor spec for highlights). `line`: max. 10 words, our own words, for the back-up file.
   - `type`: `software`, `service`, `company`, `webinar`, `case-study`, or `others` (events, articles, awards, hiring: back-up file only). Chosen by what the update is about. Webinars also get `event_date` (YYYY-MM-DD); only webinars on or after the issue date reach the shortlist.
   - `segments`: 1 or 2 of `work-management`, `enterprise-ppm`, `agencies-services`, `construction`, `software-development`, `dach-secure` (data/segments.yaml), main one first, chosen by what the update is about (a work-management vendor's construction template is `construction`).
   - Every user-facing item also gets `headline` (max. 8 words, no vendor name), `blurb` (one or two sentences, max. 45 words, our own words, no copied vendor text), `impact` (3 = new product, major release or big market move, used sparingly; 2 = feature, integration, partnership; 1 = small) and `top: true` for up to 3 suggested Highlights.
5. **Specs.** `python3 scripts/updates.py apply-specs --quarter <YYYY-Qn>` adds the highlights to each vendor's "recent updates" with a numbered source and logs them in `CHANGELOG.md`.
6. **Ranking, shortlist and picks** (Johannes, 2026-12-19: he reviews at most 50 headlines and chooses 10 to 15 for the newsletter). `python3 scripts/updates.py candidates --quarter <YYYY-Qn>` (resolve any `check (similar item …)` lines first; `--preview` prints without writing):
   - **Hard filter:** `user_facing`, a newsletter category, webinars not yet held at the issue date.
   - **Score 0 to 100** within each category, adapted from the monitoring picks page: impact 3/2/1 = 50/30/0; official vendor source (not LinkedIn) 15; suggested highlight 15; vendor not in the previous issue 10; dated in the last four weeks of the window 10. Each item carries its reasons.
   - **Shortlist of 50 by category:** product updates that change functionality or UX (types software, service) 25 (50%), company news important for users 15 (30%), upcoming webinars 5 (10%), case studies 5 (10%). At most 3 items per vendor. A category with fewer items leaves its slots to the best remaining items.
   - Writes `newsletters/<YYYY-Qn>.candidates.json` (shortlist first, every item with category, score and reasons, or why it was filtered out) and `newsletters/<YYYY-Qn>.backup.md` (every item not in the shortlist: date, a line of max. 10 words, source link). Closes the window.
   Then `python3 scripts/updates.py picks --quarter <YYYY-Qn>` suggests 12 of the 50 (6 product, 4 company, 1 webinar, 1 case study; max. 2 per vendor; the 3 best product items from 3 vendors as Highlights) in `newsletters/<YYYY-Qn>.picks.json`. Show Johannes the 50 in the project thread (category, score, vendor, headline, suggested pick or not) and apply his choice: the picks, the highlights, and under `dropped` any shortlist item he takes out of the blog article too. Until a picks page exists, his approval in the thread is the approval.
7. **Heatmap.** If the vendor data changed since the last render: `python3 scripts/build_heatmap.py` and `NODE_PATH=/opt/node-tools/node_modules node scripts/render_svg_png.cjs analysis/capability-heatmap-grouped.svg analysis/capability-heatmap-grouped.png 2`. The PNG is the blog article's featured image.
8. **HubSpot drafts.** `python3 scripts/hubspot_draft.py --quarter <YYYY-Qn> --picks newsletters/<YYYY-Qn>.picks.json --dry-run`, check `build/hubspot-<YYYY-Qn>.json` and `build/blog-<YYYY-Qn>.html`, then run it without `--dry-run`. It:
   - copies the master "Newsletter EN: PM template" (HubSpot email 541508562152; **never edited**, and `hubspot_master.py` is never rerun, because Johannes edits the master by hand), names the copy "Newsletter EN: PM <YYYY-MM>", sets the subject "Project Management Software: <Month YYYY>" and the date line (1st of the issue month), fills Highlights and Updates (sorted by segment, then type, each item with its chips and source link), keeps the subscription type "Project Management" (4460044235) and leaves recipients empty;
   - creates the blog article draft "Project Management Software Q<n> YYYY" in the blog "Bring your data to life" with the reviewed shortlist only (up to 50, minus `dropped`), Highlights first, then one section per segment, with the grouped heatmap as featured image, and points the email's website icon at it;
   - records the ids in `newsletters/<YYYY-Qn>.drafts.json`. A rerun builds fresh drafts and renames earlier unpublished ones to "REPLACED …" for Johannes to delete.
   Screenshot the email with its preview page (`https://www.jbgai.com/_hcms/preview/email/<id>?preview_key=<previewKey>&portalId=147458920`, Playwright) and check it before handing over.
9. **Welcome email** (Johannes, 2026-12-19: Claude does this, no more manual edits in the form). Once the issue content is decided, the welcome email "Newsletter EN: PM welcome" (HubSpot 542113315031, the form's follow-up email) becomes the same email as the issue plus the welcome header and the current capability map above Highlights: `python3 scripts/hubspot_welcome.py --quarter <YYYY-Qn> --picks newsletters/<YYYY-Qn>.picks.json --dry-run`, then without `--dry-run` (writes the email's draft version) and, after a preview check, with `--publish` (pushes it live, so new sign-ups get it). Render `analysis/capability-heatmap-email.png` again first if the vendor data changed (`scripts/build_email_heatmap.py`, `render_svg_png.cjs`).
10. **PR.** Commit ledger, `runs.json`, progress, candidates, back-up file, picks, drafts record, spec and CHANGELOG changes; open a PR assigned to jb-qwertz.
11. **Hand-over.** Tell Johannes in the project thread: the email draft link, the blog draft link, item counts. He publishes the article, checks the email, adds the subscriber list and presses Send in HubSpot. Claude never sends or publishes.

## Rules

- Every item needs a public source link; vendor-owned or regulatory sources for facts. No guessing: if a date or claim is unclear, leave it out or mark it for Johannes.
- The email and the article never mention GitHub, the repo, PRs or internal file paths.
- Blurbs are our own words; no copied vendor text.
