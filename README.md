# India's 2024 general election in SQL

**Saurabh Malik** · [Analytics portfolio](https://github.com/Galilio1208/ecommerce-dashboard/tree/main/portfolio) · [MRI capacity planning](https://github.com/Galilio1208/ecommerce-dashboard/tree/main/portfolio/hospital-capacity-review) · [Grid peak response](https://github.com/Galilio1208/ecommerce-dashboard/tree/main/portfolio/grid-peak-planning)

[SQL Server queries](Indian_election_result.sql) · [Query document](SQL%20Queries.docx)

## Can the seat totals and state labels be trusted?

The results contain **543 constituencies** and the party totals sum to **543 seats**. That national reconciliation passes even though **418 of 543 state labels** in the statewise file differ from the state lookup for the same ID. Use the lookup for state reporting and investigate the discrepancies before publication.

For example, Mumbai North West has a margin of 48 votes. Its state ID, S13, maps to Maharashtra. The raw statewise text says Himachal Pradesh. Surat has a zero margin because the seat was uncontested. Exclude uncontested seats when ranking close races.

## Reproduce the checks

Import the five CSVs into a scratch SQL Server database with table names matching the filenames. Convert spaces and punctuation in column names to the identifiers in the [query file](Indian_election_result.sql). Keep state and constituency identifiers as text. The original script adds an alliance field and updates records, so run that section once on a working copy.

```sql
SELECT COUNT(*) AS result_rows,
       COUNT(DISTINCT Parliament_Constituency) AS distinct_seats
FROM constituencywise_results;

SELECT SUM(Won) AS seats_won FROM partywise_results;

SELECT COUNT(*) AS state_label_mismatches
FROM statewise_results AS r
LEFT JOIN states AS s ON r.State_ID = s.State_ID
WHERE s.State_ID IS NULL OR r.State IS NULL OR r.State <> s.State;
```

## Follow the joins

| Table | What one row represents |
| --- | --- |
| [States](states.csv) | State or union territory keyed by State ID |
| [Statewise results](statewise_results.csv) | Constituency, state ID, status and margin |
| [Constituency results](constituencywise_results.csv) | Winning result with constituency and party IDs |
| [Candidate details](constituencywise_details.csv) | Ballot option, including vote totals by method |
| [Party results](partywise_results.csv) | Seats won by party |

Join candidate details through constituency ID. Aggregate votes before joining to a seat-level summary to keep seats from multiplying. The analysis uses common table expressions and window functions to rank candidates, separates electronic and postal votes, and applies the alliance assignments recorded in the script.
