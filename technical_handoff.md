# Technical handoff — LENDIQ
Build a case-management Next.js/React interface with Python FastAPI. Do not automate legally binding loan decisions. Use build_reference.py as numerical contract; CSV headers are canonical, data_dictionary.xlsx supplies types. Return numeric INR (corporate files explicitly lakh), rates as decimals, null for undefined. Use full precision internally.

## 1. Intake and evidence
Create case ID; select product; validate required amounts, tenure, annual decimal rate and evidence flags. Reject malformed input; no fabricated documents.
## 2. Financial profile
Preserve source values and calculate income, DTI, FOIR, disposable income and capacity; missing CFADS must remain null.
## 3. Product selection
Use six product rows and inclusive thresholds. Version every change.
## 4. Repayment engine
Produce monthly opening, interest, principal, capitalisation, prepayment, payment, closing and cumulative totals; final closing within INR 0.01.
## 5. Affordability and collateral
Calculate maximum EMI and principal, gross LTV, collateral coverage and haircut-adjusted recovery. Zero income invalid; unsecured LTV N/M.
## 6. Policy and exceptions
Retain all reason codes, resolve in priority order; no automatic approval. Missing evidence first.
## 7. Offer comparison
Compare EMI, APR, total interest and contribution. Enumerate feasible terms and explicitly return infeasible.
## 8. Corporate appraisal
Use three cases and monthly FISCAL cash overlays; show DSCR, reserve and funding gaps; no borrowed funds as revenue.
## 9. Credit risk and pricing
Use documented PD/LGD/EAD assumptions; show simple EL and lender contribution separately from accounting ECL.
## 10. Stress testing
Recompute ten scenarios; preserve existing fixed obligations; corporate shock applies to CFADS only.
## 11. Human review and appeal
Reviewer requests evidence, records reasoned recommendation, second reviewer handles exceptions; allow corrections and appeal. Record immutable versioned audit events.
## 12. Exports and validation
Export input snapshot, calculations, reason codes, rule version, reviewer rationale and comparison CSV; run 66 acceptance cases with specified tolerances.

## Calculation order
Validate inputs → select product → compute amortisation → affordability → collateral and risk → policy flags → alternative offers → stress and profitability → human review → export. Use methodology.md for exact formulas.

## UI
Application pipeline, case dossier, affordability breakdown, principal/interest and balance charts, schedule, eligibility boundary, collateral, offer comparison, rule checklist, stress comparison, corporate debt service and profitability waterfall. Show reference vs current inputs. Audit events include case ID, actor, time, prior/new value, policy version and reason. Return HTTP 422 for malformed fields; missing evidence returns a reviewable case. Tests: validation_cases.csv; actual statuses pending.

## Reference results
# Business insights

## Pipeline
- Insufficient information: 3,502 / 5,000
- Does not meet illustrative policy: 1,348 / 5,000
- Requires manual review: 42 / 5,000
- Meets illustrative policy: 108 / 5,000
Missing business CFADS and collateral evidence drive incomplete cases; request evidence rather than treating them as declines.

## Affordability
The demonstration vehicle request of INR 300,000 at 12% for 36 months gives EMI INR 9,964.29, FOIR 41.61%, remaining income INR 15,035.71 and maximum affordable principal INR 361,290.06. A 29-month offer at 10% is the minimum-cost feasible grid option (interest INR 38,950.89); it is conditional on availability. Longer terms reduce EMI but increase interest.

## Corporate committee review
- Working capital: annual DSCR 1.62x, year-end cash 13.11 lakh, minimum monthly cash 8.87 lakh; reserve gap 66.13 lakh. Obtain actual cash forecast and covenant documents before any decision.
- Machinery: annual DSCR 2.30x, year-end cash 80.48 lakh, minimum monthly cash 32.35 lakh; reserve gap 42.65 lakh. Obtain actual cash forecast and covenant documents before any decision.
- Expansion: annual DSCR 2.11x, year-end cash 66.21 lakh, minimum monthly cash 28.88 lakh; reserve gap 46.12 lakh. Obtain actual cash forecast and covenant documents before any decision.

## Stress and lender risk
Combined severe retail stress produces negative disposable income and fails policy. Collateral deterioration increases loss severity even when EMI is unchanged. Verify recovery costs and timing; do not use the simplified profitability model as accounting ECL or guaranteed returns. Review applicants individually, explain reasons, allow corrected information and escalate exceptions.
