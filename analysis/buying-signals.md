# Buying signals and sales-critical features

As of 2026-12-16. Research beyond vendor websites: vendor lifecycle notices, surveys, analyst coverage, public-sector procurement. Summary and ranking in [patterns.md](patterns.md#4-the-most-essential-features-to-win-customers).

Confidence: **High** = primary source (the publisher's own page or report), read directly; **Medium** = vendor-sponsored survey or vendor release about a paywalled report; **Low** = aggregated article without traceable sources.

These sources are secondary for the landscape: they are used for the analysis only, never for matrix cells.

## 1. Triggers: when buyers start looking

| Trigger | What it means for a vendor | Evidence | Confidence |
|---|---|---|---|
| Forced migrations off on-premises PM tools | Microsoft Project Online retired on 30 Sep 2026. Atlassian stopped new Jira and Confluence Data Center sales on 30 Mar 2026; end of life is 28 Mar 2029 (read-only after). Every affected customer has to choose: move to the vendor's cloud or switch. | [E1][E2] | High |
| New AI functionality | 55% of PM software buyers say adding AI prompted their latest purchase, ahead of cost or user growth (n=2,545). | [E4] | Medium |
| Security requirements | 71% rank security as critical; 39% bought because of security needs. | [E4] | Medium |
| Sovereignty and US dependency (Germany) | 85% of German firms say Germany is too dependent on US cloud providers; 64% of cloud users rethink their strategy due to US policy; 91% prefer German providers, but 71% use US ones (n=603). | [E3] | High |
| Rising project complexity | 81% of project professionals say projects got more complex; 31% of complex projects miss their full benefits. | [E7] | High |
| Public-sector sovereign workplaces (DE) | openDesk, the federal open source workplace run by ZenDiS, includes OpenProject; BWI signed a framework contract to bring it to the Bundeswehr (2025). Creates a procurement path for open source PM in German administration. | [E9][E10] | High |

## 2. What buyers ask for (sales-critical features)

1. **AI that does real work, with controls.** AI is the top purchase trigger (55%), but 41% name AI adoption as their top software challenge and 39% lack AI skills. [E4] Medium. Gartner expects 40% of enterprise apps to include task-specific agents by end of 2026 [E5], yet over 40% of agentic AI projects to be cancelled by end of 2027 for cost, unclear value or weak risk controls [E6]. High (cross-industry, not PM-specific).
2. **Security credentials.** 71% critical; buyers name encryption, access controls and audit trails. [E4] Medium.
3. **A safe migration path.** Project Online and Jira Data Center customers need imports, similar scheduling depth (Project) or self-hosting (Data Center). [E1][E2] High. Vendors already pitch this: OpenProject and Plane market Jira migration paths; ProjectLibre markets MS Project file parity (`vendors/openproject.md` [S1], `vendors/plane.md` [S1], `vendors/projectlibre.md` [S1]).
4. **Data location and sovereignty (EU, especially DE).** All surveyed German firms prefer German data centres; 51% rule out US data centres; 37% would accept limits for a sovereign German cloud. [E3] High.
5. **Support for complex and hybrid work.** 41% of organisations use hybrid PM methods [E4] (Medium); teams that use frameworks succeed more often (72% vs 61%) and PMO-equipped organisations rate complex projects more successful (63% vs 57%) [E7] (High). Points to portfolio, baselines and method flexibility rather than more task views.
6. **Fewer tools.** The average company runs 93 apps (231 in enterprises of 2,000+ staff). [E11] Low (aggregated article; no consolidation figure).

## 3. Analyst coverage

- **Gartner Magic Quadrant for Adaptive Project Management and Reporting (17 Sep 2025):** monday.com and Planview announce Leader positions. Report is paywalled; only vendor releases read. [E8] Medium.
- **Planview** is not in the 29-vendor list. It is a PPM vendor named as a Leader in [E8]; candidate for the next vendor batch (qualification check pending).

## 4. Reviews

- Review-site data (G2, Capterra) is used only through Capterra's published survey [E4]; no per-vendor review scores are used. Gap: per-vendor review scores could be added with confidence levels if wanted.

## Sources

Verification as in the vendor specs: `page_read` = page read directly; `search_results` = search extract only.

| # | Source | Type | Verification |
|---|---|---|---|
| E1 | Atlassian, Data Center end of life: https://www.atlassian.com/licensing/data-center-end-of-life (accessed 2026-12-16) | Vendor lifecycle notice | page_read |
| E2 | Microsoft Learn, Prepare for Project Online retirement: https://learn.microsoft.com/planner/prepare-for-project-online-retirement (accessed 2026-12-16) | Vendor lifecycle notice | page_read |
| E3 | Bitkom, Cloud Report 2026 (n=603 German companies, 20+ employees, CW 14–20 2026): https://www.bitkom.org/sites/main/files/2026-09/bitkom-study-report-cloud-report-2026-en.pdf (accessed 2026-12-16) | Industry association survey | page_read |
| E4 | Capterra, "AI and Security Drive Project Management Software Investment" (n=2,545, 2025-09-04): https://www.businesswire.com/news/home/20250904859415/en/AI-and-Security-Drive-Project-Management-Software-Investment-Capterra-Survey-Finds (accessed 2026-12-16) | Review-site survey (Gartner Digital Markets) | page_read |
| E5 | Gartner, 40% of enterprise apps with task-specific AI agents by 2026 (2025-08-26): https://www.gartner.com/en/newsroom/press-releases/2025-08-26-gartner-predicts-40-percent-of-enterprise-apps-will-feature-task-specific-ai-agents-by-2026-up-from-less-than-5-percent-in-2025 (accessed 2026-12-16) | Analyst press release | page_read |
| E6 | Gartner, over 40% of agentic AI projects cancelled by end of 2027 (2025-06-25): https://www.gartner.com/en/newsroom/press-releases/2025-06-25-gartner-predicts-over-40-percent-of-agentic-ai-projects-will-be-canceled-by-end-of-2027 (accessed 2026-12-16) | Analyst press release | page_read |
| E7 | PMI, Pulse of the Profession 2026 press release (2026-05-12): https://www.pmi.org/about/press-media/2026/pulse-why-complex-projects-fail-best-practices-are-not-enough-system-thinking (accessed 2026-12-16) | Professional association survey | page_read |
| E8 | monday.com, Leader in 2025 Gartner MQ for APMR (2025-09-23): https://ir.monday.com/news-and-events/news-releases/news-details/2025/monday-com-Named-a-Leader-in-the-2025-Gartner-Magic-Quadrant-for-Adaptive-Project-Management-and-Reporting-for-the-Fourth-Consecutive-Year/default.aspx; Planview release (2025-09-22): https://www.businesswire.com/news/home/20250922108857/en | Vendor releases on analyst report | page_read (monday.com), search_results (Planview) |
| E9 | Open Source Observatory (EU), "BWI/Bundeswehr chooses open source adopting openDesk" (2025-04-24): https://interoperable-europe.ec.europa.eu/collection/open-source-observatory-osor/news/bwibundeswehr-chooses-open-source-adopting-opendesk (accessed 2026-12-16) | EU public-sector news | page_read |
| E10 | openDesk (ZenDiS, on behalf of the German federal digital ministry): https://www.opendesk.eu/ (accessed 2026-12-16) | Public-sector product page | page_read |
| E11 | Qualtrics, "More tools, less clarity: the modern workplace stack": https://www.qualtrics.com/articles/employee-experience/modern-workday-stack/ (accessed 2026-12-16) | Vendor article aggregating third-party data | page_read |
