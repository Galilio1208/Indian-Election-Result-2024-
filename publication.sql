-- Release desk. Each reason can fire once per seat. Preserve the whole
-- register so an agreement in the source never looks like official sign-off.
CREATE TEMP TABLE desk AS
WITH signals AS (
    SELECT s.seat_id, s.state, s.constituency, s.margin,
           s.state <> s.raw_state AS geography,
           COALESCE(s.margin < 5000, 0) AS close_result,
           COALESCE(s.evm_gap < 0, 0) AS method_change,
           s.status = 'Uncontested' AS uncontested,
           COALESCE(s.nota > s.runner_votes, 0) AS nota_above_second,
           COALESCE(s.trailing <> s.runner_up, 0) AS runner_alias,
           COUNT(*) OVER (PARTITION BY w.name) > 1 AS repeated_name
    FROM seats s JOIN constituencywise_results w USING (seat_id)
),
scored AS (
    SELECT *,
           CASE WHEN close_result OR method_change OR uncontested OR nota_above_second THEN 1
                WHEN geography OR runner_alias OR repeated_name THEN 2
                ELSE 3 END AS priority,
           geography + close_result + method_change + uncontested + nota_above_second
             + runner_alias + repeated_name AS checks_triggered
    FROM signals
)
SELECT ROW_NUMBER() OVER (
           ORDER BY priority, checks_triggered DESC, margin IS NULL, margin, seat_id
       ) AS queue_position,
       *
FROM scored;
CREATE UNIQUE INDEX desk_seat ON desk(seat_id);

-- Controls for publication that cross input grains. None of these needs
-- an assumption about party groupings or the raw display state.
CREATE TEMP VIEW publication_failures AS
SELECT 'ballot sequence' AS issue, seat_id AS record
FROM constituencywise_details
GROUP BY seat_id HAVING MIN(serial) <> 1 OR MAX(serial) <> COUNT(*)
UNION ALL
SELECT 'party sequence', party_id FROM constituencywise_results
GROUP BY party_id HAVING MIN(sequence) <> 1 OR MAX(sequence) <> COUNT(*)
UNION ALL
SELECT 'seat numbering', state_id FROM geography
GROUP BY state_id HAVING MIN(number) <> 1 OR MAX(number) <> COUNT(*)
UNION ALL
SELECT 'state without a seat', state_id
FROM states LEFT JOIN geography USING (state_id) WHERE seat_id IS NULL
UNION ALL
SELECT 'component gap', seat_id FROM contests WHERE margin <> evm_gap + postal_gap
UNION ALL
SELECT 'runner is missing', seat_id FROM seats
WHERE status = 'Result Declared' AND (runner_up IS NULL OR margin IS NULL)
UNION ALL
SELECT 'unassigned seat', seat_id FROM seats LEFT JOIN desk USING (seat_id)
WHERE queue_position IS NULL
UNION ALL
SELECT 'missing state votes', 'national register'
WHERE (SELECT SUM(recorded_votes) FROM state_summary)
      <> (SELECT SUM(votes) FROM constituencywise_details);
