"""Reconcile the supplied five-file snapshot and regenerate the published tables."""
import argparse
import csv
import hashlib
import re
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

from chart import draw

ROOT = Path(__file__).resolve().parent
# Exact input order is checked before mapping to the typed SQLite schema.
FILES = {
    "states": (36, "State ID,State"),
    "partywise_results": (42, "Party,Won,Party ID"),
    "constituencywise_results": (543, "S.No,Parliament Constituency,Constituency Name,"
                                 "Winning Candidate,Total Votes,Margin,Constituency ID,Party ID"),
    "statewise_results": (543, "Constituency,Const. No.,Parliament Constituency,Leading Candidate,"
                          "Trailing Candidate,Margin,Status,State ID,State"),
    "constituencywise_details": (8902, "S.N.,Candidate,Party,EVM Votes,Postal Votes,"
                                 "Total Votes,% of Votes,Constituency ID"),
}
EXPORTS = {
    "review_queue": "SELECT * FROM desk ORDER BY queue_position",
    "review_workload": """SELECT priority, COUNT(*) AS seats, SUM(checks_triggered) AS triggers,
                               SUM(geography) AS label_conflicts, SUM(close_result) AS narrow_margins,
                               SUM(method_change) AS evm_reversals, SUM(uncontested) AS uncontested,
                               SUM(nota_above_second) AS nota_above_second, SUM(runner_alias) AS aliases,
                               SUM(repeated_name) AS repeated_names
                        FROM desk GROUP BY priority ORDER BY priority""",
    "seats": """SELECT seat_id, state, constituency, status, winner, party_id, winner_party,
                       winning_votes, runner_up, runner_votes, margin, entries, votes
                FROM seats ORDER BY state, constituency""",
    "states": "SELECT * FROM state_summary ORDER BY seats DESC, state",
    "party_check": "SELECT * FROM party_check ORDER BY counted DESC, party",
    "state_parties": "SELECT * FROM state_parties ORDER BY state, seats DESC, party",
    "contests": "SELECT * FROM contests ORDER BY closeness_rank, seat_id",
    "state_exceptions": """SELECT seat_id, constituency, state_id, raw_state, state AS lookup_state
                           FROM seats WHERE state <> raw_state ORDER BY state, seat_id""",
    "runner_exceptions": """SELECT seat_id, constituency, trailing AS reported, runner_up AS ballot
                            FROM seats WHERE trailing <> runner_up ORDER BY seat_id""",
    "evm_top_ten": "SELECT * FROM evm_leaders ORDER BY evm DESC, seat_id LIMIT 10",
}


def verify_snapshot(folder=ROOT):
    """Compare source files with the frozen repository revision, accepting CRLF checkouts."""
    with (ROOT / "source_register.csv").open(encoding="utf-8", newline="") as f:
        originals = list(csv.DictReader(f))
    if [r["file"] for r in originals] != [table + ".csv" for table in FILES]:
        raise ValueError("Different source file inventory")
    for row in originals:
        content = (folder / row["file"]).read_bytes().replace(b"\r\n", b"\n")
        if (hashlib.sha256(content).hexdigest() != row["sha256_lf"]
                or int(row["rows"]) != FILES[Path(row["file"]).stem][0]):
            raise ValueError(f"Unexpected snapshot for {row['file']}")
    references = {r["repository_reference"] for r in originals}
    if len(references) != 1:
        raise ValueError("Mixed source revisions")
    return references.pop()


def load(db, folder=ROOT):
    verify_snapshot(folder)
    db.row_factory = sqlite3.Row
    db.executescript((ROOT / "schema.sql").read_text(encoding="utf-8"))
    for table, (count, headers) in FILES.items():
        with (folder / f"{table}.csv").open(encoding="utf-8-sig", newline="") as stream:
            source = csv.reader(stream, strict=True)
            if next(source, []) != headers.split(","):
                raise ValueError(f"{table} header changed")
            types = [c["type"] for c in db.execute(f"PRAGMA table_info({table})")]
            insert = f"INSERT INTO {table} VALUES ({','.join('?' for _ in types)})"
            for line, row in enumerate(source, 2):
                if len(row) != len(types):
                    raise ValueError(f"{table} row {line} has an unexpected width")
                for key, (value, kind) in enumerate(zip(row, types)):
                    if not value.strip() and not (table == "statewise_results" and key == 4):
                        raise ValueError(f"{table} row {line} has an empty field")
                    if kind == "INTEGER" and not re.fullmatch(r"[0-9]+", value):
                        raise ValueError(f"{table} row {line} has an invalid count")
                    if kind == "REAL" and not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", value):
                        raise ValueError(f"{table} row {line} has an invalid share")
                db.execute(insert, row)
        if db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] != count:
            raise ValueError(f"Unexpected row count in {table}")


def normal(text):
    # Whitespace, the explicit uncontested marker and a standalone en dash
    # account for the winner and party formatting differences in this release.
    text = re.sub(r"\(\s*Uncontested\s*\)$", "", text)
    return " ".join(text.replace(" – ", " ").split())


def validate(db):
    db.executescript((ROOT / "Indian_election_result.sql").read_text(encoding="utf-8"))
    problem = db.execute("SELECT * FROM failures LIMIT 1").fetchone()
    if problem:
        raise ValueError(f"{problem['issue']} at {problem['record']}")
    db.executescript((ROOT / "publication.sql").read_text(encoding="utf-8"))
    problem = db.execute("SELECT * FROM publication_failures LIMIT 1").fetchone()
    if problem:
        raise ValueError(f"{problem['issue']} at {problem['record']}")
    rows = db.execute("SELECT * FROM seats").fetchall()
    if len(rows) != 543 or len({r["seat_id"] for r in rows}) != 543:
        raise ValueError("Expected 543 unique seat IDs after joining")
    for r in rows:
        if len({normal(r[k]) for k in ("winner", "leader", "reported_winner")}) != 1:
            raise ValueError(f"Winner mismatch at {r['seat_id']}")
        if normal(r["winner_party"]) != normal(r["party"].rsplit(" - ", 1)[0]):
            raise ValueError(f"Party mismatch at {r['seat_id']}")
        if r["runner_up"] and r["trailing"] != r["runner_up"]:
            # Four ballot names include a quoted alias omitted in the state file.
            base = re.sub(r""" (?:'[^']+'|"[^"]+"|“[^”]+”)$""", "", r["runner_up"])
            if base != r["trailing"]:
                raise ValueError(f"Runner-up mismatch at {r['seat_id']}")


def export(db, folder):
    folder.mkdir(exist_ok=True)
    draw(db, folder / "margin.svg")
    for name, query in EXPORTS.items():
        result = db.execute(query)
        with (folder / f"{name}.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(col[0] for col in result.description)
            writer.writerows(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query", help="Print one SQL query as CSV instead of exporting reports")
    args = parser.parse_args()
    with closing(sqlite3.connect(":memory:")) as db:
        load(db)
        validate(db)
        if args.query:
            db.execute("PRAGMA query_only=ON")
            result = db.execute(args.query)
            writer = csv.writer(sys.stdout, lineterminator="\n")
            writer.writerow(col[0] for col in result.description)
            writer.writerows(result)
            sys.exit(0)
        export(db, ROOT / "reports")
        print(dict(db.execute("""SELECT COUNT(*) AS seats, COUNT(margin) AS contested,
            SUM(raw_state <> state) AS label_conflicts, SUM(entries) AS candidacies,
            SUM(votes) AS votes, SUM(nota) AS nota, SUM(evm_leader <> winner) AS leader_changes
            FROM seats""").fetchone()))
