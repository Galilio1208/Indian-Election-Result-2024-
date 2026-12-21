"""Negative release tests on disposable in-memory records and local fixtures."""
import csv
import shutil
import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from audit import FILES, ROOT, load, validate, verify_snapshot
from evidence import check_record, summarize, template


class DeskControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(":memory:")
        cls.addClassCleanup(cls.db.close)
        load(cls.db)
        validate(cls.db)

    def test_overlapping_risks_deduplicated(self):
        groups = self.db.execute("""SELECT priority, count(*), sum(checks_triggered)
                                   FROM desk GROUP BY priority ORDER BY priority""")
        self.assertEqual([tuple(r) for r in groups], [(1, 19, 39), (2, 404, 410), (3, 120, 0)])
        row = self.db.execute("SELECT * FROM desk WHERE seat_id='S1327'").fetchone()
        self.assertEqual((row['close_result'], row['method_change'], row['geography']), (1, 1, 1))
        self.assertEqual(row['checks_triggered'], 3)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM publication_failures").fetchone()[0], 0)

    def test_file_change_without_row_count_change(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            for key in FILES:
                shutil.copyfile(ROOT / f"{key}.csv", root / f"{key}.csv")
            path = root / "states.csv"
            path.write_bytes(path.read_bytes().replace(b"Assam", b"ASSAM"))
            with self.assertRaisesRegex(ValueError, "Unexpected snapshot"):
                verify_snapshot(root)

    def test_ballot_sequence_gap(self):
        with sqlite3.connect(":memory:") as db:
            load(db)
            db.execute("UPDATE constituencywise_details SET serial=99 WHERE seat_id='S1327' AND serial=2")
            with self.assertRaisesRegex(ValueError, "ballot sequence"):
                validate(db)

    def test_pending_sheet_and_duplicate_seat(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "review.csv"
            template(self.db, path)
            self.assertEqual(summarize(self.db, path), {"pending": 543})
            with path.open(encoding="utf-8") as f:
                first = next(csv.DictReader(f))
            with path.open("a", encoding="utf-8", newline="") as f:
                csv.writer(f).writerow(first.values())
            with self.assertRaisesRegex(ValueError, "duplicate"):
                summarize(self.db, path)

    def test_review_record_format_with_synthetic_fixture(self):
        # Test fixtures only. The routine checks structure without visiting URLs.
        seat = dict(state="Example", winner="A", winning_votes=500, runner_up="B", margin=25)
        row = dict(source_revision="test", official_state="Example", official_winner="A",
                   winning_votes="500", official_runner="B", margin="25", reviewer="team1",
                   second_reviewer="team2", reviewed_on="2025-02-01",
                   official_url="https://results.eci.gov.in/PcResultGenJune2024/test-fixture")
        self.assertEqual(check_record(row, seat, "test"), "documented")
        for change, status in [
            ({"margin": "26"}, "discrepancy"), ({"second_reviewer": "TEAM1"}, "incomplete"),
            ({"official_url": "https://example.org/"}, "incomplete"),
            ({"source_revision": "old"}, "stale"), ({"reviewed_on": "2099-01-01"}, "incomplete")
        ]:
            self.assertEqual(check_record(dict(row, **change), seat, "test"), status)
