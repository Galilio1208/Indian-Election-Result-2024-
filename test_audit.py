"""Regression tests for this release and failures that must stop a refresh."""
import sqlite3
import unittest

from audit import load, validate


class ElectionTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        load(self.db)

    def test_national_reconciliation(self):
        validate(self.db)
        aggregate = self.db.execute("""
            SELECT COUNT(*), SUM(seats), SUM(contested), SUM(label_conflicts),
                   SUM(candidacies), SUM(evm), SUM(postal), SUM(nota), SUM(recorded_votes)
            FROM state_summary
        """).fetchone()
        self.assertEqual(tuple(aggregate),
                         (36, 543, 542, 418, 8360, 641618937, 3744508, 6372220, 645363445))
        self.assertEqual(self.db.execute("SELECT SUM(counted) FROM party_check").fetchone()[0],
                         543)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM seats WHERE runner_up <> trailing")
                         .fetchone()[0], 4)

    def test_method_gaps_and_ranking(self):
        validate(self.db)
        gaps = self.db.execute("""
            SELECT seat_id, evm_gap, postal_gap, margin FROM contests
            WHERE evm_leader <> winner ORDER BY closeness_rank
        """)
        self.assertEqual([tuple(r) for r in gaps],
                         [("S1327", -1, 49, 48), ("S188", -469, 2056, 1587)])
        self.assertEqual(self.db.execute("""
            SELECT COUNT(*) FROM contests WHERE margin <> evm_gap + postal_gap
        """).fetchone()[0], 0)
        self.assertEqual(self.db.execute("""
            SELECT COUNT(*) FROM contests WHERE margin < 5000
        """).fetchone()[0], 17)

    def test_nota_excluded_and_uncontested_seat_retained(self):
        validate(self.db)
        indore = self.db.execute("""
            SELECT nota, runner_votes, margin FROM contests WHERE seat_id = 'S1226'
        """).fetchone()
        self.assertEqual(tuple(indore), (218674, 51659, 1175092))
        surat = self.db.execute("""
            SELECT entries, runner_up, margin FROM seats WHERE seat_id = 'S0624'
        """).fetchone()
        self.assertEqual(tuple(surat), (1, None, None))

    def test_same_name_different_states(self):
        validate(self.db)
        states = self.db.execute("SELECT state FROM seats WHERE constituency = 'Aurangabad' COLLATE NOCASE")
        self.assertEqual({r[0] for r in states}, {"Maharashtra", "Bihar"})

    def test_wrong_seat_number_blocks_export(self):
        self.db.execute("UPDATE statewise_results SET number = 800 WHERE constituency = 'Jajpur'")
        with self.assertRaisesRegex(ValueError, "constituency key"):
            validate(self.db)

    def test_offsetting_party_errors_do_not_cancel_out(self):
        self.db.execute("UPDATE partywise_results SET won = won + 1 WHERE party_id = '369'")
        self.db.execute("UPDATE partywise_results SET won = won - 1 WHERE party_id = '742'")
        with self.assertRaisesRegex(ValueError, "party total"):
            validate(self.db)

    def test_top_two_tie_requires_review(self):
        self.db.execute("""UPDATE constituencywise_details
                           SET postal = postal + 48, votes = votes + 48
                           WHERE seat_id = 'S1327' AND votes = 452596""")
        with self.assertRaisesRegex(ValueError, "tie"):
            validate(self.db)

    def test_mismatched_margin(self):
        self.db.execute("UPDATE constituencywise_results SET margin = 50 WHERE seat_id = 'S1327'")
        with self.assertRaisesRegex(ValueError, "margin"):
            validate(self.db)

    def test_unbalanced_ballot(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE constituencywise_details SET votes = votes + 1")


if __name__ == "__main__":
    unittest.main()
