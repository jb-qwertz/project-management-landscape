# Cross-vendor patterns (29 vendors)

As of 2026-12-16. Based on `data/matrix.csv` and the vendor specs in `vendors/`. Segment tables are in [segments.md](segments.md). External evidence is in [buying-signals.md](buying-signals.md).

![Capability heatmap](capability-heatmap.svg)

![Segment heatmap](segment-heatmap.svg)

**How to read this.** Counts are "Yes / Partial" out of 29 and only reflect what vendors state publicly. "Not stated" is not "No". "Partial (DIY)" means the user builds it from databases, templates or formulas; it scores lower than native Partial. Confidence: **High** = counted from the specs; **Medium** = trade press; **Low** = vendor blogs or single secondary sources.

**Sample bias.** The seed list mixes global work-management leaders with DACH tools: 6 of 29 vendors have a stated HQ in Germany or Austria (awork, factro, MeisterTask, OpenProject, PlanRadar, Stackfield); 10 vendors state no HQ on the pages read. Sovereignty and EU-hosting patterns therefore weigh DACH more heavily than the global market. Confidence: High.

## 1. What all vendors have in common

| Pattern | Count (Yes / Partial) | Confidence |
|---|---|---|
| Web-based SaaS | 29 / 0 | High |
| Task management | 27 / 1 | High |
| API | 26 / 1 | High |
| Integrations | 25 / 2 | High |
| Gantt / timeline | 24 / 4 | High |
| Time tracking | 24 / 1 | High |
| AI features of some kind | 23 / 3 | High |
| Resource and capacity planning | 23 / 2 | High |
| SSO | 23 / 0 | High |
| Public pricing (at least some plans) | 23 / 1 (Procore states quote-only) | High |
| Dependencies / critical path | 22 / 2 | High |

Source: `data/matrix.csv` (generated from the vendor specs, each cell sourced there).

**Takeaway:** a cloud tool with tasks, Gantt, dependencies, time tracking, resource view, API, SSO and some AI is the entry ticket in 2026, not a differentiator.

## 2. Where and how vendors differentiate

Six archetypes, matching the approved segments. Vendors can sit in several. Each vendor's own claims are in the `self-positioning` section of its spec.

| Archetype | Vendors | How they win (vendor claims) | Confidence |
|---|---|---|---|
| Work management platforms with agents | Asana, ClickUp, monday.com, Wrike, Smartsheet, Zoho Projects, MeisterTask, Basecamp, Microsoft Planner / Project, Notion | Breadth for any team; AI agents with permissions and audit trails (Asana, monday.com, Wrike, Smartsheet); suite lock-in (Microsoft 365, Zoho); simplicity and flat price (Basecamp) | High |
| Enterprise PPM and scheduling | Planisware, Celoxis, Primavera P6, ProjectLibre, ProjectManager, GanttPRO, Microsoft Project | Portfolio optimisation and capacity (Planisware, Primavera P6); "governance without the enterprise implementation" (Celoxis, ProjectManager); MS Project file parity (ProjectLibre) | High |
| Agencies and professional services (PSA) | Scoro, Teamwork.com, awork, ActiveCollab, Paymo, Teamleader Focus | Quote-to-cash in one data model (Scoro); time, budgets and billing per client; "only PM tool built for agencies" (awork) | High |
| Construction | Procore, PlanRadar, Primavera P6 | Site documentation, drawings, defects, RFIs; unlimited free subcontractors or users (Procore, PlanRadar) | High |
| Software development | Jira, Plane, OpenProject | Sprints and backlogs; coding agents assigned from the tracker (Jira); self-hosting and Jira migration paths (Plane, OpenProject) | High |
| DACH secure collaboration | Stackfield, factro, MeisterTask, OpenProject | German hosting, GDPR, end-to-end encryption (Stackfield), "no AWS, Google Cloud or Azure" (Stackfield), BSI C5 (Stackfield) | High |

Sources: archetype assignment from `data/segments.yaml`; claims from each spec's `self-positioning` section (e.g. `vendors/scoro.md` [S1], `vendors/stackfield.md` [S1][S6], `vendors/celoxis.md` [S1], `vendors/jira.md` [S1]).

### The six differentiation axes

1. **Money, not just tasks.** Invoicing is stated by only 6 / 2 vendors (ActiveCollab, Celoxis, Paymo, Scoro, Teamleader Focus, Teamwork.com; partial: Wrike, Zoho Projects). Five of the six agency vendors have it, so billing is the clearest line between PSA tools and the rest. Budgets: 16 / 2, plus 2 DIY (factro, monday.com). Confidence: High.
2. **Portfolio and scheduling depth.** Portfolio 16 / 6; all 7 enterprise PPM vendors state portfolio and progress assessment (baselines, EVM, RAG). Critical path, baselines and EVM separate PPM tools from boards. Confidence: High.
3. **AI moves from features to agents and MCP.** AI chat or agents: 18 / 1. MCP server: 17 / 4, so most vendors now let outside AI assistants read and write their data. MCP not stated by 8 (Celoxis, factro, Paymo, PlanRadar, Primavera P6, Procore, ProjectLibre, Stackfield). Three vendors offer no built-in AI but expose MCP (ActiveCollab, Basecamp) or only basic AI (OpenProject). Confidence: High.
4. **Sovereignty and control.** Self-hosting is rare: 7 vendors (ActiveCollab, Celoxis, Jira Data Center, Microsoft Project Server, OpenProject, Plane, Stackfield). Open source: 3 (OpenProject GPL-3.0, Plane AGPL-3.0, ProjectLibre desktop CPAL-1.0). EU hosting 19 / 5; certifications 20 / 3. Confidence: High.
5. **Agile is a niche claim.** Only 5 vendors state native sprints or backlogs (ClickUp, Jira, Microsoft Planner Plan 1, OpenProject, Plane); 5 more partial. Most PSA, construction and PPM vendors do not state agile. Confidence: High.
6. **Customization of the tool itself.** Rarely stated: modules on/off 4 / 2 (ClickUp, OpenProject, Scoro, Stackfield), sidebar customization 1 / 1 (ClickUp; Asana partial). Custom fields (20) and views (16 / 4) are common. Confidence: High (counts), Low (market weight: absence may reflect what vendors publish, not what they ship).

**Notion.** In scope as `marketed_for_pm`. Dashboards and progress assessment are DIY; resources, time tracking, budgets and portfolio are not stated. With DIY scored at 0.25 it ranks in the lower half by breadth, in line with the agreed rule. Confidence: High.

## 3. The most basic features to get project management done

The minimum, derived from the matrix (table stakes in section 1). External standards (e.g. PMI frameworks) are not mapped here; PMI evidence on complexity is in [buying-signals.md](buying-signals.md).

1. **Tasks with owners, dates and status.** 27 / 1 vendors. High.
2. **A schedule view: Gantt or timeline with dependencies.** 24 / 4 and 22 / 2. High.
3. **Resource view and time tracking**, so plans meet capacity. 23 / 2 and 24 / 1. High.
4. **Progress reporting** (reports, dashboards). Data analysis 20 / 7; dashboards 16 / 1, 1 DIY. High.
5. **Sharing with people outside the team** (guests or clients). 19 / 2. High.
6. **API and integrations**, so data does not get stuck. 26 / 1 and 25 / 2. High.
7. **SSO and a security certification** for company use. 23 / 0 and 20 / 3. High.
8. **EU only: EU hosting and GDPR terms.** 19 / 5 and 18 / 2. High.

## 4. The most essential features to win customers

Ranked by strength of external evidence. Details and sources in [buying-signals.md](buying-signals.md).

| # | Feature | Why it wins | Evidence | Matrix today (Yes / Partial) | Confidence |
|---|---|---|---|---|---|
| 1 | Migration path off retiring tools (imports, MS Project parity, self-hosting) | Project Online retired 2026-09-30; Jira Data Center end of life 2029-03-28 | [E1][E2] | Self-hosting 7 / 0 | High |
| 2 | AI that does work, with permissions and audit trail | AI is the #1 purchase trigger (55%), but 41% struggle with adoption; many agent projects get cancelled for weak risk controls | [E4][E5][E6] | AI chat/agents 18 / 1; MCP 17 / 4 | Medium |
| 3 | Security credentials | 71% rank security as critical | [E4] | Certifications 20 / 3; SSO 23 / 0 | Medium |
| 4 | Data location and sovereignty (EU, esp. DE) | 91% of German firms prefer German providers; 51% rule out US data centres | [E3] | EU hosting 19 / 5 | High |
| 5 | Portfolio, baselines and hybrid methods for complex projects | 81% see rising complexity; frameworks and PMOs raise success rates; 41% run hybrid methods | [E4][E7] | Portfolio 16 / 6; agile 5 / 5 | High |
| 6 | Open source / public-sector fit (DE) | openDesk includes OpenProject; Bundeswehr framework contract | [E9][E10] | Open source 3 | High |

**Takeaway:** buyers move when a platform forces them (retirements) or when AI and security promise change. They pay for a safe migration, controllable AI and trusted data location, not for more views. Sovereignty sells in DACH, but the Bitkom gap (91% prefer German, 71% use US) shows preference does not automatically win the deal.

## 5. Open points and uncertainty

- **Pricing pages rendered by script:** ProjectManager and Zoho Projects prices did not load when read, so "Public pricing" is "Not stated" for them; Planisware and Primavera P6 publish no prices. High.
- **Customization and collaboration are under-reported:** comments/chat (11 / 2) and file sharing (16) are likely more common than stated, because vendor pages rarely list them. Treat low counts there as "not published", not "missing". Medium.
- **Company facts:** HQ missing for 10 vendors and founding year for 18; LinkedIn could not be read from the research environment. High.
- **New vendor added:** Planview (Gartner APMR Leader 2025, [buying-signals.md](buying-signals.md) E8) added on 2026-12-17 ([vendors/planview.md](../vendors/planview.md)). Sections 1–3 and 5 still describe the 29 seed vendors; recount at the next monthly run.
- **Segment overlaps:** Microsoft Planner / Project (work management + PPM), Primavera P6 (PPM + construction), MeisterTask and OpenProject (each in two segments); bases are listed in `data/segments.yaml`. High.
