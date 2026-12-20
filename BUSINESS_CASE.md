# Publication controls for a constituency results desk

[SQL audit](README.md) · [Seat register](reports/seats.csv) · [Control tests](test_audit.py)

**Decision — keep geography under review.** The file balances at 543 seats, yet 418 state labels conflict with the ID lookup. A results editor needs separate evidence for national totals, local attribution and narrow margins. This proposal uses a historical snapshot. Independent official verification remains open.

## Business requirements and ownership

A results editor approves publication scope and corrections. The analyst owns repeatable joins and exception reports. A source steward checks upstream versions, raw labels and candidate aliases. A second reviewer independently confirms disputed seats and close contests against the [official results](https://results.eci.gov.in/PcResultGenJune2024/index.htm). Exclude turnout estimates, projections and coalition forecasts.

| Risk in an unchecked process | Proposed control |
| --- | --- |
| Join seats by display name and trust a balanced total | Join by ID, retain conflicting labels and reconcile each party |
| Rank every ballot entry as a person | Keep NOTA in the vote total and exclude it from candidate ranks |
| Treat an uncontested zero as a close race | Publish a blank margin and show the seat separately |

```mermaid
flowchart TD
  A[Archive five inputs] --> B{Keys and votes valid?}
  B -->|No| C[Quarantine batch]
  B -->|Yes| D[Build register and reconcile parties]
  D --> E[Review geography and names]
  E --> F{Official evidence recorded?}
  F -->|Pending| G[Keep affected results provisional]
  F -->|Verified| H[Editor signs version and corrections log]
```

## Data dictionary and acceptance criteria

A seat is one constituency, identified by state code and local number. One ballot record is a seat and serial pair. Total votes include electronic and postal votes for all entries. A margin is the winner’s combined votes less the second candidate’s combined votes. Each method gap compares those same two candidates. A negative electronic gap means the final winner trailed on that component.

| ID and user story | Functional requirement | User acceptance example |
| --- | --- | --- |
| E1 · As editor I need the correct map | Match the state ID, retain raw text and flag disagreement | [State exceptions](reports/state_exceptions.csv) contain 418 rows. Himachal Pradesh has four lookup seats. Both Aurangabad seats survive |
| E2 · As researcher I need complete vote totals | Aggregate before joining, exclude NOTA only from ranks | Retain 645,363,445 votes. In Indore the runner-up has 51,659 votes despite 218,674 for NOTA. [Contests](reports/contests.csv) |
| E3 · As reviewer I need to replicate close margins | Separate uncontested seats and verify each component sum | Surat has a blank margin. Mumbai North West yields −1 + 49 = 48. Exactly 542 contested margins reconcile |
| E4 · As editor I need a release stop | Reject tied ranks, broken keys and party differences even when offset | [All 42 categories](reports/party_check.csv) reconcile. A one-seat transfer between parties must fail [the negative test suite](test_audit.py) |

## Review effort and launch plan

A first pass on 418 conflicts at an assumed three minutes each needs **20.9 reviewer hours**. A two-hour automated precheck pays for its time if it saves more than 17 seconds per conflict. Test on 25 cases with and without prefilled IDs, comparing minutes, missed errors and false matches. Never infer accuracy from faster review.

- **Dry run.** Freeze file versions, run the SQL audit, assign exceptions and review all 17 margins below 5,000 votes along with the two EVM reversals. Deduplicate by seat before allocating work.
- **Editorial review.** Record the official source, reviewer, date and decision per disputed seat. Resolve the four formatting differences in [runner-up names](reports/runner_exceptions.csv).
- **Release.** Require zero blocking test failures and independent sign-off for the published geography. Keep the previous release and a public correction log if later evidence changes an assignment.
