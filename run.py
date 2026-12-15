"""Generate request quality reports using only Python's standard library."""
from __future__ import annotations

import argparse
import csv
import sqlite3
from datetime import date
from pathlib import Path

from dashboard import render_dashboard

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "requests.csv"
QUERIES = (
    "overview",
    "quality_rules",
    "review_queue",
    "monthly_trend",
    "team_summary",
    "request_features",
)
COLUMNS = (
    "request_id",
    "reference_code",
    "opened_on",
    "due_on",
    "closed_on",
    "status",
    "team",
    "required_documents",
    "received_documents",
)


def load_data(connection: sqlite3.Connection) -> None:
    connection.executescript((ROOT / "sql" / "schema.sql").read_text(encoding="utf-8"))
    with DATA.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if tuple(reader.fieldnames or ()) != COLUMNS:
            raise ValueError("Unexpected CSV columns; regenerate data/requests.csv")
        records = []
        for record in reader:
            record["closed_on"] = record["closed_on"] or None
            record["team"] = record["team"] or None
            for column in ("required_documents", "received_documents"):
                record[column] = int(record[column])
            records.append(record)
    if not records:
        raise ValueError("The input CSV has no records")
    placeholders = ", ".join(":" + column for column in COLUMNS)
    connection.executemany(
        f"INSERT INTO requests ({', '.join(COLUMNS)}) VALUES ({placeholders})",
        records,
    )


def export_query(
    connection: sqlite3.Connection, name: str, cutoff: str, output_dir: Path
) -> list[dict[str, object]]:
    sql = (ROOT / "sql" / f"{name}.sql").read_text(encoding="utf-8")
    cursor = connection.execute(sql, {"cutoff": cutoff})
    fieldnames = [column[0] for column in cursor.description]
    rows = [dict(zip(fieldnames, row)) for row in cursor.fetchall()]
    with (output_dir / f"{name}.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return rows


def write_summary(results: dict[str, list[dict[str, object]]], cutoff: str, output_dir: Path) -> None:
    overview = results["overview"][0]
    rule_lines = "\n".join(
        f"| {row['rule']} | {row['affected_requests']} |"
        for row in results["quality_rules"]
    )
    summary = f"""# Data quality report

Dataset snapshot: 2026-09-30. Overdue cutoff: {cutoff}. All records are fictional.

| Metric | Value |
| --- | ---: |
| Requests | {overview['total_requests']} |
| Open requests | {overview['open_requests']} |
| Closed requests | {overview['closed_requests']} |
| Overdue open requests | {overview['overdue_open_requests']} |
| Requests with incomplete documents | {overview['incomplete_document_requests']} |
| Requests without team | {overview['requests_without_team']} |
| Requests with at least one quality issue | {overview['requests_with_quality_issue']} |
| Duplicate reference groups | {overview['duplicate_reference_groups']} |

## Quality checks

| Rule | Affected requests |
| --- | ---: |
{rule_lines}

The rules can overlap, so their counts must not be added together. Only the overdue measure uses the cutoff date; other measures describe the fixed snapshot. The review queue contains the 50 highest-priority flagged records. It identifies candidates for human review and makes no automatic changes.
"""
    (output_dir / "summary.md").write_text(summary, encoding="utf-8")


def parse_cutoff(value: str) -> str:
    # SQL compares ISO dates as text, so alternate date formats would sort incorrectly.
    try:
        if date.fromisoformat(value).isoformat() == value:
            return value
    except ValueError:
        pass
    raise argparse.ArgumentTypeError("use a valid date in YYYY-MM-DD format")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--overdue-cutoff", "--as-of", dest="cutoff", default="2026-09-30",
        type=parse_cutoff,
        help="date used only to mark overdue open requests (YYYY-MM-DD)",
    )
    parser.add_argument("--output-dir", type=Path, default=ROOT / "reports")
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(":memory:") as connection:
        load_data(connection)
        results = {
            name: export_query(connection, name, args.cutoff, args.output_dir)
            for name in QUERIES
        }
    write_summary(results, args.cutoff, args.output_dir)
    render_dashboard(results, args.cutoff, args.output_dir)
    print(f"Created {len(QUERIES)} CSV reports, a summary and English/Portuguese dashboards in {args.output_dir}")


if __name__ == "__main__":
    main()
