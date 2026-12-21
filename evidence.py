"""Check a private copy of the review file. No network calls or public writes."""
import argparse
import csv
import re
import sqlite3
from collections import Counter
from contextlib import closing
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

from audit import ROOT, load, normal, validate, verify_snapshot

FIELDS = [
    "seat_id", "source_revision", "official_url", "official_state",
    "official_winner", "winning_votes", "official_runner", "margin",
    "reviewer", "second_reviewer", "reviewed_on",
]


def check_record(record, seat, revision):
    if record["source_revision"] != revision:
        return "stale"
    if not any(record[k] for k in FIELDS[2:]):
        return "pending"
    try:
        url = urlsplit(record["official_url"])
        checked = date.fromisoformat(record["reviewed_on"])
    except ValueError:
        return "incomplete"
    if (url.scheme != "https" or url.netloc.lower() != "results.eci.gov.in"
            or not url.path.startswith("/PcResultGenJune2024/") or not url.path.split("/")[-1]
            or checked < date(2024, 6, 4) or checked > date.today()):
        return "incomplete"
    people = {record[k].casefold() for k in ("reviewer", "second_reviewer")}
    if len(people) != 2 or not all(re.fullmatch(r"[a-z0-9_-]{2,32}", p) for p in people):
        return "incomplete"
    # Match exact text after the same harmless formatting normalization as
    # the ballot checks. Never guess which differing alias is correct.
    expected = (seat["state"], normal(seat["winner"]), str(seat["winning_votes"]),
                normal(seat["runner_up"] or ""), str(seat["margin"]) if seat["margin"] is not None else "")
    found = (record["official_state"], normal(record["official_winner"]), record["winning_votes"],
             normal(record["official_runner"]), record["margin"])
    return "documented" if expected == found else "discrepancy"


def summarize(db, path):
    revision = verify_snapshot()
    seats = {r["seat_id"]: r for r in db.execute("SELECT * FROM seats")}
    statuses = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream, strict=True)
        if rows.fieldnames != FIELDS:
            raise ValueError("Unexpected evidence columns")
        for raw in rows:
            if None in raw or None in raw.values():
                raise ValueError("Malformed evidence row")
            record = {k: v.strip() for k, v in raw.items()}
            key = record["seat_id"]
            if key not in seats or key in statuses:
                raise ValueError("Unknown or duplicate seat")
            statuses[key] = check_record(record, seats[key], revision)
    return Counter(statuses.get(key, "pending") for key in seats)


def template(db, path):
    revision = verify_snapshot()
    with path.open("x", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        for row in db.execute("SELECT seat_id FROM desk ORDER BY queue_position"):
            writer.writerow(dict(seat_id=row["seat_id"], source_revision=revision))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--template", type=Path, help="Create a new, blank private review copy")
    parser.add_argument("--check", type=Path, help="Check review records against the audited seats")
    args = parser.parse_args()
    with closing(sqlite3.connect(":memory:")) as db:
        load(db)
        validate(db)
        if args.template:
            template(db, args.template)
        if args.check:
            result = summarize(db, args.check)
            print(dict(result))
            if result["documented"] != 543:
                raise SystemExit("HOLD. Missing evidence or unresolved discrepancies.")
            print("Ready for editorial review. Authenticity and release require human approval.")
        elif not args.template:
            parser.error("Choose --template or --check")
