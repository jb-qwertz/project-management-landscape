# External newsletter: Project Management Software

Quarterly newsletter for external subscribers, built from public vendor news on the vendors in `data/vendors.yaml`. Modelled on the "Renewable Energy Operations" newsletter of the monitoring-landscaping repo (read-only reference): same layout v4, HubSpot drafts, picks page and blog article, adapted where the decisions below say so.

## Decisions

| Date | Decision |
|---|---|
| 2026-12-17 | Name: "Project Management Software". Tagline: "Your quarterly update: Project Management Software". |
| 2026-12-17 | Quarterly, not monthly: issues in January, April, July and October. |
| 2026-12-17 | Research run on the first day of each quarter (1 Jan, 1 Apr, 1 Jul, 1 Oct). Each run covers everything since the previous run. First run 2027-01-01, covering Q4 2026 (2026-10-01 to 2026-12-31). |
| 2026-12-17 | Sources: any public source (vendor websites, newsrooms, blogs, changelogs, LinkedIn). Vendor email newsletters are paused for now (no Outlook folder yet); may be added later. |
| 2026-12-17 | Content: product and company updates, plus webinars and case studies. Everything else (events, articles, awards, hiring) goes only into the blog article, with the type tag "Others". |
| 2026-12-17 | Tags: **Segment** (the six segments of `data/segments.yaml`; replaces "Asset" in the monitoring newsletter) and **Type** (Software, Service, Company, Webinar, Case study). Tags describe the update, not the vendor. |
| 2026-12-17 | HubSpot: subscription type "Project Management" and form "newsletter Project Management EN form (2026-12-17)" set up by Johannes. The form goes live once the first issue exists. |
| 2026-12-17 | Blog: each issue also becomes an article in the existing blog "Bring your data to life", titled "Project Management Software Q<n> YYYY" (quarter covered). |
| 2026-12-17 | Email master "Newsletter EN: PM template": Claude copies the "Newsletter EN: RE Ops template" and changes name, tagline and tag legend; design unchanged. Each issue copies the master; the master is never edited per issue. |
| 2026-12-17 | The email never mentions GitHub, the repo, PRs or internal file paths. Summaries are our own words with links; no copied vendor text. |
| 2026-12-18 | Welcome email "Newsletter EN: PM welcome" (HubSpot email 542113315031, draft) for form sign-ups: copy of the master with a small capability heatmap (`analysis/capability-heatmap-email.png`, nine capability groups) right above Highlights, 3 highlights and 7 updates from Q4 2026, no links in the items. Built by `scripts/hubspot_welcome.py`; sources are kept in the script. |
| 2026-12-19 | Ranking before review: hard filter on news that affects customers and users directly (no thought leadership, no internal operational shifts), score, then a shortlist of 50 by category: product updates that change functionality or UX 50%, company news 30%, upcoming webinars 10%, case studies 10%. Johannes reviews the 50 and chooses 10 to 15 for the newsletter. Details: `quarterly-update.md`, step 6. |
| 2026-12-19 | The blog article shows only the reviewed top 50. Everything else is kept in the repo as one line of max. 10 words with its source link (`newsletters/<YYYY-Qn>.backup.md`). |
| 2026-12-19 | Each quarter, Claude replaces the welcome email's content with the new issue (same items), keeping the welcome header and the capability map. Two versions of the same email: welcome (form follow-up) and the quarterly send. |

## Open items

- Research runbook, ledger and scripts: done 2026-12-18 (`docs/quarterly-update.md`, `scripts/updates.py`, `scripts/hubspot_draft.py`). A test fetch on 2026-12-18 recorded Q4 2026 items up to that day; the run on 2027-01-01 continues from there.
- Picks page and relevance score for the quarterly selection.
