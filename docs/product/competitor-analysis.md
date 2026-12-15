# Product Research — ConvertLabs & Market Analysis

**Project:** KezekAI | **Issue:** [#4](https://github.com/Olzhas-KHusain/kezekAI/issues/4)  
**Status:** Desk research consolidated; evidence collected; live validation and repository review pending.

## 1. Executive summary

ConvertLabs is a vertical B2B SaaS product for cleaning and home-service operators. Its value proposition is to connect customer booking, staff scheduling and payment collection in one operational workflow. It is a useful commercial reference for kezekAI, but its international traction does not establish demand in Kazakhstan. The proposed local opportunity must be tested with actual customers rather than treated as a proven market gap.

## 2. TrustMRR revenue evidence

The supplied TrustMRR screenshot shows $29,177 in revenue over the selected last-30-days period, a 5% increase versus the comparison period, and a Stripe API verification notice dated December 12, 2026, 02:07 AM. The browser tab displays a different figure ($29,969); this report uses the figure shown inside the chart rather than the tab title. These are screenshot observations, not a fresh independent audit. Rolling 30-day revenue is not necessarily MRR, profit or recurring subscription revenue. The accompanying overview screenshot shows $27,293 MRR, 463 active subscriptions and $2,288,649 all-time revenue. Subscriptions are not necessarily unique customers. Churn, margins and revenue composition remain unverified.

Evidence: [verification chart](screenshots/trustmrr-verification.png) and [MRR overview](screenshots/trustmrr-overview.png). Source: https://trustmrr.com/startup/convertlabs. Both original screenshots were re-inspected and the figures confirmed.

A separate indexed TrustMRR snapshot retrieved on December 15 displays a November 19 verification timestamp, $27,181 rolling revenue in the body and $27,420 MRR. Its title shows another rolling figure ($28,547). These inconsistent and differently dated values must not be combined with the December screenshot or represented as current live revenue. The listing explicitly identifies Stripe verification.

## 3. Product and pricing evidence

| Evidence | Suggested filename | Status |
|---|---|---|
| TrustMRR revenue chart | screenshots/trustmrr-verification.png | Collected; included in evidence bundle |
| ConvertLabs homepage | screenshots/convertlabs-homepage.png | Collected; included in evidence bundle |
| ConvertLabs pricing | screenshots/convertlabs-pricing.png | Collected; included in evidence bundle |
| Signup | screenshots/convertlabs-signup.png | Collected; included in evidence bundle |
| Calendar and scheduler | screenshots/convertlabs-calendar.png; screenshots/convertlabs-scheduler.png | Collected; included in evidence bundle |

Evidence files are included in the companion bundle; repository upload is still pending. Preserve original dates and remove secrets before upload. Public product demonstrations are not live tests.

Evidence links: [convertlabs-homepage](screenshots/convertlabs-homepage.png), [convertlabs-pricing](screenshots/convertlabs-pricing.png), [convertlabs-signup](screenshots/convertlabs-signup.png), [convertlabs-calendar](screenshots/convertlabs-calendar.png), [convertlabs-scheduler](screenshots/convertlabs-scheduler.png).

## 4. Pricing and positioning

| Plan | Monthly price (USD) | Annual price (USD) | Intended segment |
|---|---:|---:|---|
| Basic | 67 | 670 | Small operators |
| Professional | 197 | 1,970 | Growing teams |
| Enterprise | 397 | 3,970 | Larger or multi-location operations |

The subscription model charges for operational capabilities rather than each booking. Standard payment-processing charges remain separate. The annual prices are published by the vendor; the annual discount is approximately 16.7%. The vendor advertises a seven-day trial and setup assistance. Official pages disagree about certain feature entitlements and when a payment card is required; these details require a live account or vendor confirmation before being treated as definitive.

Sources: https://convertlabs.io/pricing ; https://convertlabs.io/llms ; https://convertlabs.io/

### Target audience and workflow

The primary buyer is a cleaning-business owner or manager. Operational users include dispatchers, cleaners and customers. The workflow is: customer selects a service and time → booking is recorded → staff are assigned → service is delivered → payment and follow-up are handled. The vendor also markets the product to other home-service businesses. Its advertised customer and booking counts are vendor claims, not independently audited metrics.

The [official billing guide](https://help.convertlabs.io/es/account/billing) confirms the monthly and annual amounts and shows capacity and automation limits by tier. The scheduler is listed for Professional and Enterprise. Avoid assuming that every advertised capability is available in Basic.

## 5. Onboarding and core features

| Capability | Observed evidence | Potential value |
|---|---|---|
| Online booking | Public website and feature descriptions | Reduce manual intake |
| Calendar | Supplied calendar screenshot | Central visibility of jobs and availability |
| Scheduler | Supplied scheduler screenshot | Assign work and identify schedule conflicts |
| Customer self-service | Official feature page | Reduce routine administrative requests |
| Payments | Official website | Connect collection to completed work |
| Automated communication | Official feature page | Reduce repetitive reminders and follow-up |
| Recurring jobs | Official website | Support repeat service relationships |

The calendar and scheduler screenshots show marketing demonstrations, not independently tested production functionality. Source: https://convertlabs.io/features

### Onboarding and retention

The supplied registration screenshot shows email/password registration, Google and Apple sign-in options, a minimum eight-character password including a number, and a seven-day trial. The initial form appears short. Full onboarding friction remains unknown: business configuration, service pricing, staff invitations, payment setup and time to first successful booking have not been tested.

Potential retention mechanisms include stored customer records, recurring appointments, staff schedules, payment history and automated communications. These are plausible mechanisms, not measured retention outcomes. Actual activation, Day-7 retention and churn are unavailable.

## 6. Real customer complaints

Search the exact product name and domain with customer reviews and complaints. Exclude similarly named conversion-marketing businesses. Inspect review dates, ratings, referral labels and actual criticism. Do not treat feature requests, marketing testimonials or AI-generated summaries as verified defects. Do not count syndicated reviews twice.

### Evidence register
| ID | Source / date | Rating / provenance | Reported limitation (paraphrased) | Interpretation |
|---|---|---|---|---|
| C01 | [Capterra](https://www.capterra.com/p/238498/Convertlabs/), 2021-10-25 | 5/5; vendor-referred | Reviewer reported some features were not fully implemented | Historical completeness concern; no specific workflow named |
| C02 | [Capterra](https://www.capterra.com/p/238498/Convertlabs/), 2021-10-25 | 5/5; vendor-referred | Reviewer acknowledged the product had fewer features than some alternatives | Historical breadth concern, not a current defect |
| C03 | [Capterra](https://www.capterra.com/p/238498/Convertlabs/), 2021-10-25 | 5/5; vendor-referred; developer perspective | Reviewer described a process for submitting missing features | Context only; not counted as a complaint |

### Coverage and limitations
- Capterra and [GetApp](https://www.getapp.com/operations-management-software/a/convertlabs/) each display four reviews and a 5/5 aggregate. Their samples may overlap; do not add them as independent observations.
- [Trustpilot](https://www.trustpilot.com/review/convertlabs.io) displays two five-star reviews dated December 2023 and a 3.8 TrustScore. Neither is a negative review.
- Two historical limitations were identified, both in positive vendor-referred reviews. Zero 1–3-star reviews were identified in the inspected samples. This does not establish that none exist elsewhere.
- The [feature-request board](https://convertlabs.canny.io/) is a follow-up source; no individual request was verified in this report.

- [G2](https://www.g2.com/products/convertlabs/reviews): one visible review dated September 19, 2024, rated 3.5/5, excluded from the aggregate as a guest/non-business review. It reports no negative points; it is not a 1–3-star complaint.

### Product implications
Feature completeness suggests testing the entire KezekAI booking lifecycle before expanding scope. It does not justify claiming that ConvertLabs lacks a specific modern feature. The evidence is too sparse and old to rank recurring customer pains or estimate prevalence.

The Capterra aggregate and rating distribution were rechecked during consolidation. Individual historical review details are retained from the earlier research; they were not independently rechecked in this pass. Further review mining and dated evidence capture remain open. No minimum complaint count is specified in Issue #4.

## 7. Missing workflows and opportunities

KezekAI's supplied specification describes a public Kazakhstan catalog, customer/admin/employee roles, server-calculated prices and duration, qualified employee reservation, and explicit booking/job state transitions. The earlier review of the supplied OpenAPI contract reports public directory, catalog, availability, booking, cancellation, payment and employee job operations. The latest supplied progress screenshots report payment and messaging code but no live provider verification. A contract is not proof of production behavior.

| Workflow | Competitor evidence | KezekAI status | Priority / validation |
|---|---|---|---|
| Discover services across local businesses | ConvertLabs explicitly says it is not a marketplace; BookingKoala advertises a marketplace program | Catalog documented | P0: observe search-to-booking conversion in one city |
| Local payment and deposit | ConvertLabs and Calendesk advertise Stripe | Freedom Pay implementation documented; live unverified; Kaspi deferred | P0: test real merchant eligibility and payment lifecycle with consent |
| WhatsApp coordination | Calendesk advertises WhatsApp; ConvertLabs native two-way flow not established | Adapter documented; live delivery unverified | P0: validate opt-in, reminder delivery and fallback |
| Customer rescheduling | Calendesk advertises booking updates | No dedicated customer reschedule operation in the earlier OpenAPI review | P1: observe actual change requests; design atomic move only if justified |
| Recurring services | ConvertLabs and Calendesk advertise repeat appointments | Outside V1 scope | P1: validate repeat demand and scheduling exceptions |
| Group/crew allocation | Calendesk group bookings; BookingKoala teams | V1 reserves one employee | P2: validate need separately for each vertical |
| External calendar sync | Calendesk advertises sync | Internal calendar; external sync outside current scope | P2: measure duplicate-entry pain |
| AI-assisted booking | Calendesk MCP documented | No MCP confirmed | P2: compare against existing UI before implementation |
| Local language and price fit | Competitor localization and willingness to pay not established | Russian UI documented; Kazakh support not established | P1: test comprehension and actual spending |

P0 = validate reliability of core value; P1 = investigate after core flow; P2 = defer pending evidence. These are proposed research priorities, not approved roadmap changes.

### Acceptance experiments
1. Discovery: a real customer searches by city/category, selects a service, sees a valid quote and completes a booking. Record completion, errors and elapsed time.
2. Merchant coordination: owner publishes a service, confirms a request and employee completes the task. Record manual interventions and duplicate/conflicting reservations.
3. Payments and reminders: use authorized test accounts first, then consented live pilot; verify webhook reconciliation, expired holds and notification delivery. Never count simulated transactions as revenue.
4. Rescheduling: collect examples of actual changes and compare cancel/rebook with an atomic move. Preserve price, authorization and availability checks.

### Decision rule
Promote a gap only when real user evidence shows recurring pain and the proposed solution improves a measurable outcome. A missing public description is not proof of a competitor gap. Do not implement all features for parity.

## 8. Benchmark: three real competitors

ConvertLabs is the revenue reference. Three additional real alternatives are Calendesk (appointment and AI workflows), BookingKoala (home-service operations), and Jobber (field-service operations). This replaces the earlier provisional shortlist that included ZenMaid. The selection spans the current multi-industry direction; it is not a market-share ranking.

| Product | Entry monthly price, USD | Other advertised tiers | Pricing driver |
|---|---:|---|---|
| ConvertLabs | 67 | 197 / 397 | Capability tiers |
| Calendesk | 97 | 147 / custom | Staff, bookings and messaging limits; annual equivalents 79 / 117 |
| BookingKoala | 27 | 57 / 197+ | Provider/storage/contact capacity |
| Jobber | 49 (earlier vendor snapshot; recheck) | 139 / 199 (earlier snapshot) | Features and user count; annual one-user offers 29 / 99 / 149 |
| KezekAI | Not established | 15,000 KZT/month target assumption | Proposed business subscription, not observed willingness to pay |

Prices are advertised snapshots, not equivalent packages. Taxes, payment fees, extra users, regional eligibility and promotions can change effective cost.

### Onboarding and retention
| Product | Observed or advertised onboarding | Potential retention hooks | Friction to test |
|---|---|---|---|
| ConvertLabs | Signup and seven-day trial; setup/migration assistance | Customer history, recurring jobs | Configure pricing, staff and payments |
| Calendesk | 14-day no-card trial; basic registration | Calendar sync, subscriptions, reminders | Configure services, hours and permissions |
| BookingKoala | Trial and templates; learning resources | Repeat bookings, customer/provider accounts, referral tools | Configure industry-specific forms and capacity |
| Jobber | No-card trial; assisted setup varies by plan | Quotes, invoices, client history and follow-ups | Configure service workflow and team |
| KezekAI | Owner registration and service publication documented | Catalog, booking history and employee tasks | Measure first publication and completed booking |

No measured activation, churn, Day-7 retention or time-to-value is available for these products in this research. Retention hooks are mechanisms, not outcomes.

### Workflow comparison
| Capability | ConvertLabs | Calendesk | BookingKoala | Jobber | KezekAI |
|---|---|---|---|---|---|
| Online booking and staff scheduling | Advertised | Advertised | Advertised | Advertised | Documented implementation |
| Customer payments | Stripe | Stripe | Card payments | Online payments | Freedom Pay code; live unverified |
| Recurring workflows | Advertised | Advertised | Not assessed here | Not assessed here | Outside V1 |
| AI booking via MCP | Not established | Advertised | Not established | Not established | Not established |
| Public discovery across businesses | Vendor says not a marketplace | Not established | Marketplace program advertised | Not established | Kazakhstan catalog documented |
| Local WhatsApp workflow | Not established | Integration advertised | Not established | Not established | Adapter; live unverified |

Unknown does not mean absent. Competitor features are vendor descriptions; KezekAI status is based on supplied project documentation, not independent runtime tests.

### Unit economics comparison
Competitor CAC, gross margin, LTV, churn, infrastructure cost and realized ARPU are unavailable from the reviewed sources. ConvertLabs' observed 30-day revenue cannot establish any of them. Use subscription prices as positioning evidence only. The earlier research records KezekAI unit-economics.md as modeling target ARPU of 15,000 KZT and CAC of 30,000 KZT as assumptions, not measured values. Validate actual contribution margin and CAC payback using paid cohorts. Do not divide competitor revenue by advertised customer counts from different periods.

### Decision
Prioritize local discovery and reliable booking completion over feature parity. Test whether owners value reduced manual coordination and whether customers can find and book local services. BookingKoala's marketplace program means discovery alone is not a globally unique advantage. Calendesk demonstrates that MCP is already a competitive capability, not proof that KezekAI needs it immediately.

Calendesk's public MCP repository advertises AI-assisted appointment operations. The public Python adapter forwards calls to a hosted gateway; it is not the booking engine. No live connection or security audit was performed. MCP is a possible later experiment, not a requirement of this issue. Existing authorization and reservation rules must remain authoritative.

## 9. Kill/Pivot criteria

Test whether a Kazakhstan service-business segment has recurring booking coordination pain, will adopt KezekAI, and can support a viable business. Start with one clearly defined segment and city for interpretable evidence; this is a proposed experiment, not a change to the universal product scope.

### Decision gates
| Gate | Measurement and proposed threshold | If missed |
|---|---|---|
| Problem | At least 15 genuine target-user Mom Test interviews; at least 8 describe a recurring problem with a concrete past example | Pivot segment/problem; do not infer demand from compliments |
| Commitment | At least 3 concrete pilot commitments, LOIs or paid deposits; report type separately | Revisit offer, buyer and pricing; repeat targeted outreach |
| Activation | At least 4 of 5 pilot businesses publish a service and complete one real booking within seven days | Fix onboarding/core workflow before acquisition |
| Retention | At least 3 of 5 activated pilot businesses complete another meaningful workflow in days 7–14; report denominator and observation window | Investigate recurring value and workflow fit |
| Reliability | Zero known cross-tenant leaks or duplicate confirmed reservations in acceptance tests; payment/notification outcomes reconciled | Stop affected rollout until corrected |
| Economics | Positive contribution margin per paying business; proposed CAC payback <= 6 months using observed cohort data | Change pricing, acquisition or cost structure; do not scale on assumptions |
| AI value | In a later approved test, AI workflow reduces median task time by >= 25% without worse completion or unauthorized actions | Defer MCP/AI expansion; retain conventional UI |

All numerical thresholds except the rubric's 15-interview minimum are proposed team choices. Small pilot samples are directional, not statistically conclusive. Missing data means inconclusive, not pass or fail. The 5-pilot experiment is not automatically evidence of the rubric's acquisition requirement; verify active external teams separately.

### Measurement protocol
- Recruit real buyers/operators in the selected segment, not non-target classmates or family. Ask about past booking incidents, current tools, actual spending and time lost before pitching.
- Define activation as first completed real booking, not signup. Record acquisition source, signup, publication, booking completion and repeat use with anonymized IDs.
- Record actual revenue, variable provider/hosting/support costs and acquisition spend. Contribution margin = revenue minus attributable variable costs. CAC payback = CAC / monthly contribution per acquired paying business; undefined if contribution is non-positive.
- Record consent, evidence links, denominator, dates, exclusions and missing observations. Do not invent interviews, LOIs or deposits.

### Decision policy
Continue if core demand and commitment gates pass and safety gates are met. Pivot if evidence rejects the segment, problem, channel or pricing; change one major hypothesis at a time. Stop the tested proposition if two properly executed validation cycles fail demand and commitment gates without a credible alternative hypothesis. Pause immediately for unresolved critical security or payment integrity defects. Team approval is required before changing scope.

### Current evidence and course requirements
Supplied SPEC/PROGRESS screenshots state that initial interviews and demand validation were not confirmed. The course requires at least 15 real interviews and at least three of six AI-era validation methods. Proposed methods: anti-wrapper test, real-friction landing page, and pricing/commitment proof. None is claimed complete here. The 100-complaint method is not claimed. Record the timing deviation explicitly rather than backdating this gate.

### Course compliance boundary
The rubric §1.5 requires the competitive teardown and Kill/Pivot gate up front; this report cannot retroactively establish that timing. Sections 1.2–1.4 separately require agent-review artifacts, 15 interviews and three completed validation methods. The 100+ complaint quota applies if pain mining is selected as one of those methods; this report does not meet that quota. Section 1.5 also requires early live V1, 20 external users or 5 active pilot teams, instrumented acquisition and Day-7 retention, real unit economics, a growth loop and three post-launch feedback-to-ship cycles within 24 hours. These are separate project deliverables, not claimed by Issue #4.

### Decision log (to be completed by team)
| Date | Gate | Evidence | Outcome | Decision / owner |
|---|---|---|---|---|
| 2026-12-15 | Proposed thresholds | This document | Pending approval | Team to approve before next validation cycle |

## 10. Conclusions

Track A (course §1.1): KezekAI pursues a localized Kazakhstan edition, not a blind clone. ConvertLabs demonstrates a revenue-generating category, not proven Kazakhstan demand. Prioritize local discovery, reliable booking completion, and merchant payment and messaging validation. Avoid feature parity and new MCP implementation until real user evidence supports investment. The project documentation reports existing implementation; this report does not independently verify production behavior.

## 11. Sources and verification scope

- [TrustMRR listing](https://trustmrr.com/startup/convertlabs) — indexed snapshot checked during consolidation; original screenshots included in evidence bundle.
- [ConvertLabs homepage](https://convertlabs.io/), [pricing](https://convertlabs.io/pricing), [billing guide](https://help.convertlabs.io/es/account/billing), [features](https://convertlabs.io/features), [product information](https://convertlabs.io/llms).
- [Capterra](https://www.capterra.com/p/238498/Convertlabs/), [GetApp](https://www.getapp.com/operations-management-software/a/convertlabs/), [Trustpilot](https://www.trustpilot.com/review/convertlabs.io), [feature requests](https://convertlabs.canny.io/).
- [Calendesk pricing](https://calendesk.com/pricing), [MCP](https://calendesk.com/appointment-booking-mcp), [repository](https://github.com/Calendesk/calendesk-mcp-server).
- [BookingKoala pricing](https://www.bookingkoala.com/pricing), [marketplace information](https://start.bookingkoala.com/).
- [Jobber pricing](https://www.getjobber.com/pricing/).
- KezekAI SPEC.md and PROGRESS.md screenshots; prior research records referring to openapi.yaml, unit-economics.md and final-project-requirements.md.pdf. The original course rubric and unit-economics.md were reopened for this revision. The OpenAPI findings remain contract-level evidence.

ConvertLabs pricing, Calendesk pricing, BookingKoala pricing, TrustMRR listing and Capterra rating distribution were rechecked on December 15 using indexed public pages. Other details are carried forward from the six earlier reports and are not represented as newly verified. No live onboarding, interviews, paid pilot or production test was conducted for this report.

## 12. Issue #4 acceptance checklist

| Issue task | Report section | Status |
|---|---|---|
| Collect TrustMRR revenue evidence | 2 | Verified listing and original screenshots collected; repository upload pending |
| Collect product and pricing screenshots | 3 | Screenshots collected; repository upload pending |
| Analyze pricing and positioning | 4 | Desk analysis documented |
| Analyze onboarding and core features | 5 | Public UI analysis; live onboarding not tested |
| Research real customer complaints | 6 | Initial research documented; evidence limited |
| Identify missing workflows | 7 | Hypotheses documented; user validation pending |
| Benchmark three real competitors | 8 | Desk benchmark documented |
| Define Kill/Pivot criteria | 9 | Proposed thresholds; team approval pending |
| Document findings in docs/product/ | Entire report | File prepared; repository commit and review pending |

Evidence collection is supported by the companion screenshots; do not mark live validation or repository delivery complete until performed. Issue closure is subject to team review.
