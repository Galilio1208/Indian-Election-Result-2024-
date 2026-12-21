# Results desk · Publication controls and handover

[Audit overview](README.md) · [Source register](source_register.csv) · [Review queue](reports/review_queue.csv) · [Review workload](reports/review_workload.csv) · [Controls in SQL](publication.sql)

## Executive decision

**Hold external publication pending official checks.** Reconstructing all 542 contested margins establishes consistency inside the supplied data. It leaves the extraction history unresolved. Give the first 19 seats to the results editor for outcome review. Keep all 543 seats in the verification register.

Seven screening rules produce **449 triggers across 423 seats**. Grouping by constituency ID avoids 26 duplicate assignments. Two electronic lead reversals also fall within the 17 narrow margins. Counting each signal as a separate seat would overstate workload.

| Review order | Seats | Triggers | Assignment |
| --- | ---: | ---: | --- |
| P1 · Outcome | 19 | 39 | Review 17 margins below 5,000 votes, one uncontested seat and one contest where NOTA exceeds the runner-up. Check any method reversal in this group. |
| P2 · Geography and identity | 404 | 410 | Resolve remaining label conflicts, shared names and runner-up aliases. |
| P3 · Routine | 120 | 0 | Check the official record even when the internal screens agree. |
| **Total** | **543** | **449** | One review assignment per constituency |

Priority controls sequence, never the standard of proof. Mumbai North West illustrates the distinction. A source label conflict, a 48-vote margin and a change of leader between electronic and total votes generate one assignment with three checks.

## Business requirements

The results editor decides whether a version is safe to release. The analyst prepares an internally reconciled register. A source steward preserves the original files and records any superseding release. Two reviewers independently check evidence. The editor resolves mismatches and maintains the correction history.

| ID | Requirement | Acceptance evidence |
| --- | --- | --- |
| R1 | Reject a changed snapshot even when its shape and national totals survive | [Source fingerprints](source_register.csv) and a same-row-count mutation test |
| R2 | Retain one assignment per seat and preserve every reason | [Queue](reports/review_queue.csv) ordered by priority, count of signals, margin and stable seat ID |
| R3 | Keep conflicting source labels and check ballot arithmetic independently | [418 geographic exceptions](reports/state_exceptions.csv), [four name differences](reports/runner_exceptions.csv) and [542 margins](reports/contests.csv) |
| R4 | Hold unresolved evidence and prevent a single reviewer from satisfying both checks | [Private evidence checker](evidence.py) and [negative tests](test_publication.py) |
| R5 | Keep publication approval separate from automated checks | Named human decision, date and version in the editorial release log, currently pending |

## Architecture and operating process

```mermaid
flowchart LR
    A[Five CSVs] --> C[Snapshot check]
    B[Source register] --> C
    C --> D[Typed SQLite tables]
    D --> E[Vote and join controls]
    E --> F[Seat register]
    F --> G[Seven SQL screens]
    G --> H[One row per seat]
    H --> I[Public aggregate reports and dashboard]
    H --> J[Blank private verification template]
    K[Reviewer evidence] --> L[Local completeness and comparison check]
    J --> L
```

```mermaid
flowchart TD
    A[Archive input version] --> B{Internal controls pass?}
    B -->|No| C[Quarantine and investigate]
    B -->|Yes| D[Assign P1 then P2 then P3]
    D --> E[Two reviewers compare official records]
    E --> F{Evidence complete and values agree?}
    F -->|No| G[Preserve differences and refer to editor]
    G --> E
    F -->|Yes| H[Editor validates source and correction log]
    H --> I{Signed release decision?}
    I -->|No| G
    I -->|Yes| J[Publish approved version]
```

## Data quality and provenance

The [five source files](source_register.csv) match the files in [repository revision 0e3414b](https://github.com/Galilio1208/Indian-Election-Result-2024-/tree/0e3414b1b001232ffc0d3834e8cb97e67420fa3f). The register pins their row counts and SHA-256 fingerprints after normalizing CRLF line endings to LF. That revision is a reproducible reference point. The actual upstream download time, tool, transformation history and independent source attestation remain unknown.

The checks cover 36 state or union territory IDs, 42 seat-winning categories, 543 winners, 543 geography records and 8,902 ballot entries. The snapshot passes key and range checks, consecutive ballot and party sequence checks, constituency numbering within each state, state-to-national vote reconciliation and margin component arithmetic. Consecutive numbering is specific to this release. A future file with legitimate gaps needs a reviewed rule change.

The screening signals count 418 conflicting labels, 17 narrow margins, two method reversals, one uncontested result, one NOTA exception, four runner-up aliases and six seats sharing a normalized name. Triggers are review prompts. They do not establish errors in official election results.

## User acceptance and private review

Run the [standard audit commands](README.md#reproduce-the-audit) first. Use a private folder outside the repository for completed review records. The example filename assumes the parent directory is private.

```sh
python evidence.py --template ../seat-review.csv
python evidence.py --check ../seat-review.csv
```

The first command creates a new file without replacing an existing one. The second returns a nonzero status on a blank worksheet, with 543 pending records. This is the expected hold condition.

- **Reviewer.** Keep the supplied seat ID and revision. Enter the official state, winner, winning votes, runner-up and margin independently of the analytical register. Use integer counts without grouping separators. Surat has zero recorded votes and blank runner-up and margin. Record the seat-specific official results URL and date in YYYY-MM-DD form.
- **Second reviewer.** Verify the same source independently and record distinct internal reviewer codes. An alias or spelling mismatch stays open until the editor resolves it against the source.
- **Editor.** Inspect unknown or duplicate IDs, stale revisions, missing evidence and discrepancies. Two distinct codes and a matching URL pattern cannot authenticate a reviewer or prove that a source was visited. The checker performs no network requests. A complete sheet advances to human review only.

| Test | Expected outcome |
| --- | --- |
| Change one state name without changing the record count | Stop before loading |
| Introduce a missing ballot serial while preserving votes | Stop the publication check |
| Choose P1 in the dashboard and filter to EVM reversals | Two seats remain |
| Give the same reviewer two roles or enter a different margin | Hold for correction |
| Leave all evidence fields empty | Hold all 543 records |

## Rollout and limits

1. **Dry run.** Freeze the registered files and run the mutation tests. Assign outcome checks first. Keep the dashboard explicitly provisional.
2. **Controlled verification.** Record the official release version, retrieval date and source references in the private archive. Separate collection from approval. Report outstanding seats by priority, then resolve discrepancies without overwriting the original extract.
3. **Release and corrections.** Issue a version only after the editor signs the evidence and records the scope. For a revision, preserve both snapshots, regenerate the queue, compare changed seats and repeat checks. Withdraw affected records if a post-release conflict appears.

The local review has no completed official records. Neither a national reconciliation nor matching local files resolve source authenticity. Turnout, coalition outcomes and political projections are outside scope.
