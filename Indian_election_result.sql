-- SQLite analysis after schema.sql and the five CSV imports. All derived
-- objects live in the temporary schema of a fresh run.

-- One seat per state code and local number. Validate the reconstructed ID
-- against the independently supplied parliament label before exporting.
CREATE TEMP VIEW geography AS
SELECT s.state_id, s.state, r.constituency, r.raw_state,
       r.state_id || r.number AS seat_id, r.number, r.parliament,
       r.leader, r.trailing, r.margin, r.status
FROM statewise_results r JOIN states s USING (state_id);

-- Keep the original project's historical alliance assumptions isolated
-- from the input tables. They do not determine any result or vote rank.
CREATE TEMP VIEW party_check AS
SELECT p.party_id, p.party,
       CASE
           WHEN p.party_id IN ('369','1745','805','3529','160','2070','83',
                              '664','860','804','3165','1142','1458','1658') THEN 'NDA'
           WHEN p.party_id IN ('742','1','140','3482','547','545','544','582',
                              '772','834','852','911','1046','3620','1420',
                              '2484','1534','1680','3369','1847') THEN 'I.N.D.I.A'
           ELSE 'Other'
       END AS original_group,
       p.won AS reported, COUNT(w.seat_id) AS counted
FROM partywise_results p
LEFT JOIN constituencywise_results w USING (party_id)
GROUP BY p.party_id, p.party, p.won;

-- All recorded votes enter the denominator, including None of the Above.
CREATE TEMP TABLE ballots AS
SELECT seat_id, COUNT(*) AS options, SUM(candidate <> 'NOTA') AS entries,
       SUM(candidate = 'NOTA') AS nota_rows,
       SUM(CASE WHEN candidate = 'NOTA' THEN votes ELSE 0 END) AS nota,
       SUM(evm) AS evm, SUM(postal) AS postal, SUM(votes) AS votes
FROM constituencywise_details GROUP BY seat_id;

-- Rank candidates within ID. Keep ties visible for review. Serial order
-- resolves display order only, never a tie for first or second place.
CREATE TEMP TABLE ranked AS
SELECT d.*,
       RANK() OVER (PARTITION BY seat_id ORDER BY votes DESC) AS place,
       RANK() OVER (PARTITION BY seat_id ORDER BY evm DESC) AS evm_place
FROM constituencywise_details d
WHERE candidate <> 'NOTA';
CREATE INDEX ranked_seat ON ranked(seat_id, place);

-- Do not join raw ballot rows to the seat count. The checks in audit.py
-- reject any tie or missing row that could change this table's grain.
CREATE TEMP TABLE seats AS
SELECT g.state_id, g.state, g.constituency, g.seat_id, g.status,
       g.raw_state, g.leader, g.trailing, w.winner AS reported_winner,
       f.candidate AS winner, f.party AS winner_party, p.party_id, p.party,
       p.original_group, f.votes AS winning_votes, t.candidate AS runner_up,
       t.votes AS runner_votes, f.votes - t.votes AS margin,
       f.evm - t.evm AS evm_gap, f.postal - t.postal AS postal_gap,
       e.candidate AS evm_leader,
       b.entries, b.evm, b.postal, b.nota, b.votes
FROM geography g
JOIN constituencywise_results w USING (seat_id)
JOIN party_check p USING (party_id)
JOIN ballots b USING (seat_id)
JOIN ranked f ON f.seat_id = g.seat_id AND f.place = 1
LEFT JOIN ranked t ON t.seat_id = g.seat_id AND t.place = 2
LEFT JOIN ranked e ON e.seat_id = g.seat_id AND e.evm_place = 1
                    AND g.status = 'Result Declared';

-- Contested races only. Each signed gap is winner minus runner-up.
CREATE TEMP VIEW contests AS
SELECT RANK() OVER (ORDER BY margin) AS closeness_rank,
       seat_id, state, constituency, winner, runner_up, winning_votes,
       runner_votes, evm_gap, postal_gap, margin, evm_leader, nota, votes
FROM seats WHERE status = 'Result Declared';

-- State-level participation is measured in candidacies, not unique names.
-- Winning party IDs include the Independent category.
CREATE TEMP VIEW state_summary AS
SELECT state_id, state, COUNT(*) AS seats, COUNT(margin) AS contested,
       SUM(raw_state <> state) AS label_conflicts,
       SUM(entries) AS candidacies, COUNT(DISTINCT party_id) AS winning_groups,
       SUM(evm) AS evm, SUM(postal) AS postal, SUM(nota) AS nota,
       SUM(votes) AS recorded_votes
FROM seats GROUP BY state_id, state;

CREATE TEMP VIEW state_parties AS
SELECT state_id, state, party_id, party, original_group, COUNT(*) AS seats
FROM seats GROUP BY state_id, state, party_id, party, original_group;

-- Recalculate all margins and cross-check the imported files. Each row
-- represents a blocking issue. Label exceptions are handled separately.
CREATE TEMP VIEW failures AS
SELECT 'constituency key or name' AS issue, g.seat_id AS record
FROM geography g LEFT JOIN constituencywise_results w USING (seat_id)
WHERE w.seat_id IS NULL OR w.parliament <> g.parliament
   OR w.parliament <> w.name || '(' || g.number || ')'
   OR w.name <> REPLACE(UPPER(g.constituency), ' ', '')
UNION ALL
SELECT 'missing geography or ballot', w.seat_id
FROM constituencywise_results w
LEFT JOIN geography g USING (seat_id) LEFT JOIN ballots b USING (seat_id)
WHERE g.seat_id IS NULL OR b.seat_id IS NULL
UNION ALL
SELECT 'unresolved candidate tie', seat_id FROM ranked
GROUP BY seat_id HAVING SUM(place = 1) > 1 OR SUM(place = 2) > 1 OR SUM(evm_place = 1) > 1
UNION ALL
SELECT 'contest status or NOTA coverage', seat_id
FROM geography JOIN ballots USING (seat_id)
WHERE (status = 'Uncontested' AND
       (entries <> 1 OR votes <> 0 OR nota_rows <> 0 OR trailing <> '' OR margin <> 0))
   OR (status = 'Result Declared' AND
       (entries < 2 OR votes = 0 OR nota_rows <> 1 OR trailing = '' OR margin <= 0))
UNION ALL
SELECT 'vote percentage', d.seat_id
FROM constituencywise_details d JOIN ballots b USING (seat_id)
WHERE ABS(d.vote_pct - COALESCE(d.votes * 100.0 / NULLIF(b.votes, 0), 0)) > 0.005001
UNION ALL
SELECT 'winner total or margin', s.seat_id
FROM seats s JOIN constituencywise_results w USING (seat_id)
JOIN geography g USING (seat_id)
WHERE s.winning_votes <> w.winner_votes OR COALESCE(s.margin, 0) <> w.margin
   OR g.margin <> w.margin
UNION ALL
SELECT 'party total', party_id FROM party_check WHERE reported <> counted;

-- Reusable detail for the original EVM leaderboard and vote-method queries.
CREATE TEMP VIEW evm_leaders AS
SELECT g.state, g.constituency, r.seat_id, r.candidate, r.evm, r.postal, r.votes
FROM ranked r JOIN geography g USING (seat_id)
WHERE r.evm_place = 1 AND g.status = 'Result Declared';
