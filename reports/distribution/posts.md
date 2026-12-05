# Distribution drafts (P26)

Drafts for the channels in spec §9. Nothing here has been posted. Before posting:

- The links below point to the project site (https://johnpospisil.github.io/disaster-aid-politics/) and the repository. They work only once the repository is public and GitHub Pages is switched on (Settings → Pages → Source: GitHub Actions); until then they return 404. Open each one before posting.
- Wait for the political scientist's review (P25) if any finding changes.
- Keep the wording neutral: associations, never intent; every administration described the same way.

Every number below is from the report and passes `make validate`, except the Texas figures in draft 4, which come from `app/data.json` (raw rates, all request types, 1980–2026).

---

## 1. Political science and emergency management communities

*For: researchers and practitioners (Political Methodology and EM listservs, Bluesky/X academic circles, a working-paper post). Tone: methods first, invites critique.*

**Subject: New data and code: political predictors of FEMA declaration approvals, 1980–2026, with denials**

I've put together a replication-ready analysis of presidential disaster declarations that includes FEMA's turned-down requests (OpenFEMA Declaration Denials), not just approvals: 4,914 requests, 1,303 of them denied.

Holding NOAA-recorded damage constant (1996–2026, 1,924 major-disaster requests, state, hazard and administration fixed effects):

- A governor from the president's party is associated with approval about 3 points higher. That is stable from +2.9 to +4.3 across 96 specifications but borderline (p 0.01–0.12).
- Swing states are not approved more often under any of six definitions. The point estimate is negative, unlike Reeves (2011), whose outcome was declarations rather than approval given a request.
- The co-partisan gap in Public Assistance dollars depends on a few catastrophes and disappears without them.
- A proxy regression discontinuity at FEMA's per-capita indicator shows a jump of about 11.5 points (robust p = 0.053) but no political difference near the line.

The largest out-of-sample departure is 2025–26: Trump II's first 445 days were approved at 69% against 87% predicted by earlier decision patterns, with the shortfall among other-party governors. Obama's first 445 days ran above prediction, with the excess among co-partisan governors.

The weak point is damage measurement: NOAA Storm Events is a public proxy for FEMA's own assessments and misses some catastrophes almost entirely. I'd especially welcome views on identification, the swing definition and whether FEMA's preliminary damage assessments (about 2008 on) are worth collecting.

Report: https://johnpospisil.github.io/disaster-aid-politics/report/ · Data (one row per request, CSV with codebook): https://johnpospisil.github.io/disaster-aid-politics/data/ · Code: https://github.com/johnpospisil/disaster-aid-politics (`make all` rebuilds everything from public sources)

---

## 2. Climate and disaster reporters

*For: national climate and disaster desks. Tone: news first, what is new, what the data can and cannot say.*

**Subject: Data: FEMA disaster decisions have slowed under each recent president; 2025–26 approvals fall well below past patterns**

A new analysis of every governor's request for a federal disaster declaration since 1980, including the 1,303 FEMA turned down, finds:

- **Waits have lengthened for two decades.** The median time from a governor's request to a decision rose from about a week under Reagan through Clinton to 11–12 days under Bush and Obama, 16 under Trump's first term, 20 under Biden and 50 under Trump's second term, for requests made to April 2026.
- **2025–26 breaks the historical pattern.** Based on how earlier administrations decided similar requests, about 87% of Trump II's requests in his first 445 days would have been approved; 69% were. The gap is among states whose governor is not a Republican. These data cannot say why: governor party also overlaps heavily with region this term, and requests still pending are not published.
- **Over 30 years, damage, not politics, explains most decisions.** Swing states are not approved more often. States whose governor shares the president's party are approved about 3 points more often after accounting for damage, a small and statistically borderline gap.

All figures are associations, not evidence of intent. Damage comes from NOAA's Storm Events database, which under-records some catastrophes (it records $0 for the January 2025 Los Angeles fires).

Full report, methods and limitations: https://johnpospisil.github.io/disaster-aid-politics/report/. Every state's requests on one timeline: https://johnpospisil.github.io/disaster-aid-politics/explorer/. Happy to walk through the data or run a state-specific cut.

---

## 3. Local reporters in affected states (template)

*For: statehouse and local news reporters. One email per state, filled from the state explorer. Tone: their state's record, compared fairly.*

**Subject: How [State]'s federal disaster requests have fared since 1980**

Since 1980, [State] has asked for a federal disaster or emergency declaration [N] times. [K] were approved ([X]%), against [Y]% across all states. Its median wait from request to decision was [D] days (all states: 10). Federal Public Assistance to [State] declarations since 1998 totals $[P] billion in 2025 dollars.

These are raw rates. They do not adjust for how severe each disaster was, which is the main driver of approval nationally. A state with many small requests will show a lower rate for that reason alone.

The interactive explorer shows each request on a timeline, with its recorded damage relative to FEMA's threshold, the aid that followed and the decision time: https://johnpospisil.github.io/disaster-aid-politics/explorer/#[ST]. The national analysis, with methods: https://johnpospisil.github.io/disaster-aid-politics/report/.

**Example, Texas:** 93 of 138 requests approved since 1980 (67%), against 81% across all states. Median wait 7 days (all states 10). $30.3 billion in Public Assistance since 1998. Raw rates, not adjusted for damage. Link: https://johnpospisil.github.io/disaster-aid-politics/explorer/#TX.

---

## 4. r/PoliticalDiscussion

*Rules: a self-post that opens a discussion with a question; no link-only posts; neutral framing. Tone: question first, findings as context.*

**Title: Do presidents approve disaster declarations more readily for politically useful states? 46 years of FEMA requests, including denials**

Governors ask the President to declare a major disaster; the President decides, advised by FEMA. A long-running question is whether politics enters that decision. I looked at every request since 1980, including the ones turned down, and compared them with the recorded damage.

What the data show (1996–2026, damage held constant):

- Swing states are not approved more often, under six different definitions of "swing".
- States whose governor shares the president's party are approved about 3 points more often, a small and statistically borderline gap that shows up under presidents of both parties.
- Waits from request to decision have lengthened under each recent administration, from about a week in the 1990s to 50 days in 2025–26.
- In 2025–26, approvals ran well below what earlier decision patterns predict (69% vs 87%), concentrated among states with Democratic governors. Under Obama's first 15 months, approvals ran above prediction, concentrated among states with Democratic governors too.

None of this shows intent. Damage data are imperfect, and FEMA weighs things the data don't capture.

**Discussion questions:** FEMA's Review Council has discussed raising the damage threshold and shifting smaller disasters to states. Would a higher, firmer threshold make these decisions less open to politics, or just move the discretion elsewhere? And what would convince you that political alignment, rather than event size or region, explains a gap like 2025–26's?

Methods and full results: https://johnpospisil.github.io/disaster-aid-politics/report/

---

## 5. r/dataisbeautiful

*Rules: title tag [OC]; the image is the post; the first comment gives the source and tools. Image: `reports/figures/chart2_admin_comparison.png` (approval and wait by administration).*

**Title: [OC] Federal disaster declarations: damage-adjusted approval held at 84–88% from Clinton to Biden, then 77% in 2025–26, while median waits rose from 7 days (Clinton) to 50**

**First comment:**

Source: OpenFEMA Disaster Declarations Summaries and Declaration Denials (every governor's request since 1980, including 1,303 denials); NOAA Storm Events for damage; Census population; FEMA's per-capita damage indicator from the Federal Register.

Tools: Python (pandas, statsmodels, lifelines), matplotlib, Quarto.

How to read it: "damage-adjusted" approval is the average predicted approval if every 1996–2026 request had been decided under that administration, from a logit with damage, deaths, hazard and state controls. Waits are Kaplan–Meier medians from request to decision; requests still pending aren't published, so the most recent waits are understated. Associations only, not evidence of intent.

Full report and code: https://johnpospisil.github.io/disaster-aid-politics/report/
