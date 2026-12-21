# India's 2024 general election in SQL

[Interactive case study](https://galilio1208.github.io/Galilio1208/cases/election.html) · [2-minute walkthrough](https://galilio1208.github.io/Galilio1208/cases/election.html#film) · [Implementation and acceptance tests](IMPLEMENTATION.md)

[![Verify analysis](https://github.com/Galilio1208/Indian-Election-Result-2024-/actions/workflows/analysis.yml/badge.svg?branch=main)](https://github.com/Galilio1208/Indian-Election-Result-2024-/actions/workflows/analysis.yml) · [Portfolio](https://galilio1208.github.io/Galilio1208/) · [Business requirements and acceptance tests](BUSINESS_CASE.md) · [Live dashboard](https://galilio1208.github.io/Galilio1208/dashboards/election.html)

**Saurabh Malik** · [Analytics portfolio](https://github.com/Galilio1208)

**All 543 seats reconcile by party. Yet 418 constituency records carry a state label that conflicts with their state ID.** Grouping by the raw label would give Himachal Pradesh 416 seats. The lookup assigns it four. A national seat count alone would miss the error.

[Seat register](reports/seats.csv) · [State totals](reports/states.csv) · [State exceptions](reports/state_exceptions.csv) · [Contested margins](reports/contests.csv) · [SQL analysis](Indian_election_result.sql)

**Review 19 outcome-sensitive seats first.** Seven rules produce 449 review triggers on 423 distinct seats. The [editorial queue](reports/review_queue.csv) assigns one record per seat and retains every reason. The remaining 120 seats need routine confirmation. [Official verification](IMPLEMENTATION.md#user-acceptance-and-private-review) is pending across the register.

## What to check before publishing

1. **Build state reports from IDs.** Match the state code and local constituency number to the constituency ID. Check the parliamentary label independently. Aurangabad, Hamirpur and Maharajganj each appear in two states. Combining seats by name would collapse six seats into three. Send the 418 conflicting labels to the data owner for verification.
2. **Keep all votes in the denominator.** The files record 641,618,937 electronic votes and 3,744,508 postal votes. Their sum of **645,363,445** includes 6,372,220 votes for None of the Above (NOTA). Counting NOTA as a candidate would change the runner-up in Indore. Its 218,674 votes exceed the second candidate’s 51,659.
3. **Rank only contested seats.** Surat contributes one seat and has no runner-up. Its source margin of zero becomes a blank in the seat register. Of the remaining 542 contests, 17 have margins below 5,000 votes. Mumbai North West has the smallest margin at 48.

## Why both voting methods matter

In two constituencies the candidate with the most electronic voting machine (EVM) votes finished second on combined votes. The chart compares the final winner with the runner-up by voting method. The two differences add to the published margin in every contested seat.

![Mumbai North West combines a one-vote EVM deficit with a 49-vote postal advantage. Jajpur combines a 469-vote EVM deficit with a 2,056-vote postal advantage.](reports/margin.svg)

[Inspect all 542 margins](reports/contests.csv) · [Top ten constituency EVM leaders by votes](reports/evm_top_ten.csv)

## Reproduce the audit

Use Python 3.10 or newer with SQLite 3.25 or newer. All commands run offline from the repository root using the Python standard library.

```bash
python audit.py
python dashboard.py
python -m unittest -v
```

The [runner](audit.py) creates an in-memory database from the [schema](schema.sql), loads all five CSVs and executes the [SQL](Indian_election_result.sql). A successful run regenerates the [reports](reports/) without changing the inputs. Each run begins with a fresh database. The [tests](test_audit.py) exercise the snapshot and intentionally introduce broken joins, a tie, an incorrect margin, invalid vote totals and offsetting party errors.

To explore the validated tables, pass one read-only query. These examples revisit the original constituency, voting method and state breakdowns.

```bash
python audit.py --query "SELECT state, constituency, winner, party, margin FROM seats WHERE seat_id = 'S2437'"
python audit.py --query "SELECT candidate, evm, postal, votes FROM constituencywise_details WHERE seat_id = 'S2417' ORDER BY votes DESC, serial"
python audit.py --query "SELECT party, seats FROM state_parties WHERE state = 'Andhra Pradesh' ORDER BY seats DESC"
python audit.py --query "SELECT constituency, winner, runner_up FROM seats WHERE state = 'Maharashtra' ORDER BY constituency"
```

## What the checks establish

| Input | Grain and controls |
| --- | --- |
| [State lookup](states.csv) | 36 state and union territory IDs with unique display labels |
| [State results](statewise_results.csv) | 543 unique state and local seat number pairs. Preserve the raw label for review. |
| [Winners](constituencywise_results.csv) | 543 distinct seat IDs. Check winners, votes, margins and party IDs. |
| [Ballot details](constituencywise_details.csv) | 8,902 entries keyed by seat and serial number. Verify vote arithmetic and reported percentages to rounding precision. |
| [Party results](partywise_results.csv) | Reconcile [each of 42 winning categories](reports/party_check.csv) independently, including the Independent category. |

SQL aggregates votes by seat before joining the seat totals. Candidate ranks exclude NOTA and use combined votes. Ties for either of the first two places or for the EVM lead stop the run for review. The 8,360 candidate entries include Surat and count candidacies. A name can recur across seats.

Winner checks allow spacing differences and the uncontested marker. The party comparison handles one standalone dash variant. Four runner-up names include quoted aliases missing from the state file. [Both spellings](reports/runner_exceptions.csv) remain visible for review. A different name beyond these formatting rules blocks the refresh.

## Scope and source history

The [source register](source_register.csv) pins the five CSVs to a reproducible repository snapshot. The runner checks their content fingerprints before import. The upstream extraction date and procedure are undocumented. These checks establish internal consistency. Confirm the source and geography against the [Election Commission of India](https://results.eci.gov.in/PcResultGenJune2024/index.htm) before external publication. Recorded votes alone cannot establish turnout.

The [original query document](SQL%20Queries.docx) and [SQL Server version](https://github.com/Galilio1208/Indian-Election-Result-2024-/blob/0e3414b1b001232ffc0d3834e8cb97e67420fa3f/Indian_election_result.sql) provide historical context. The [state and party breakdown](reports/state_parties.csv) retains the original script's alliance assumptions as `original_group`. These labels are analytical choices, carry no official status and do not determine the rankings or seat counts.

The [dashboard generator](dashboard.py) embeds the checked reports in a [self-contained HTML file](dashboard.html). Download it to explore the results offline.
