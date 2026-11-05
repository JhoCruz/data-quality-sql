"""Check SQL rules with small examples whose expected results are explicit."""
from __future__ import annotations

import sqlite3
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class SqlRulesTest(unittest.TestCase):
    def setUp(self) -> None:
        self.connection = sqlite3.connect(":memory:")
        self.connection.row_factory = sqlite3.Row
        self.connection.executescript(
            (ROOT / "sql" / "schema.sql").read_text(encoding="utf-8")
        )
        self.addCleanup(self.connection.close)

    def add_request(self, request_id: str, **changes: object) -> None:
        record = {
            "request_id": request_id,
            "reference_code": "REF-" + request_id,
            "opened_on": "2026-09-01",
            "due_on": "2026-10-05",
            "closed_on": None,
            "status": "open",
            "team": "Alpha",
            "required_documents": 2,
            "received_documents": 2,
        }
        record.update(changes)
        columns = ", ".join(record)
        values = ", ".join(":" + column for column in record)
        self.connection.execute(
            f"INSERT INTO requests ({columns}) VALUES ({values})", record
        )

    def query(self, name: str) -> list[dict[str, object]]:
        sql = (ROOT / "sql" / f"{name}.sql").read_text(encoding="utf-8")
        return [dict(row) for row in self.connection.execute(sql, {"cutoff": "2026-09-30"})]

    def test_overdue_boundary_and_invalid_due_date(self) -> None:
        self.add_request("before", due_on="2026-09-29")
        self.add_request("on", due_on="2026-09-30")
        self.add_request("after", due_on="2026-10-01")
        self.add_request("closed", due_on="2026-09-29",
                         status="closed", closed_on="2026-09-29")
        self.add_request("invalid", opened_on="2026-09-30", due_on="2026-09-29")

        features = {row["request_id"]: row for row in self.query("request_features")}
        self.assertEqual(
            {key: row["overdue_open"] for key, row in features.items()},
            {"before": 1, "on": 0, "after": 0, "closed": 0, "invalid": 0},
        )
        self.assertEqual(features["invalid"]["due_before_opened"], 1)
        self.assertEqual(self.query("overview")[0]["overdue_open_requests"], 1)
        self.assertEqual(self.query("team_summary")[0]["overdue_open_requests"], 1)
        self.assertEqual(
            [row["request_id"] for row in self.query("review_queue")],
            ["before", "invalid"],
        )

    def test_overlapping_rules_count_requests_once_in_overview(self) -> None:
        self.add_request("A", reference_code="DUPLICATE", team=None, received_documents=1)
        self.add_request("B", reference_code="DUPLICATE")
        self.add_request("C")

        overview = self.query("overview")[0]
        rules = {row["rule"]: row["affected_requests"] for row in self.query("quality_rules")}
        self.assertEqual(overview["requests_with_quality_issue"], 2)
        self.assertEqual(overview["duplicate_reference_groups"], 1)
        self.assertEqual(rules, {
            "duplicate_reference": 2, "missing_team": 1, "incomplete_documents": 1,
            "due_before_opened": 0, "status_date_conflict": 0,
        })
        features = {row["request_id"]: row for row in self.query("request_features")}
        self.assertEqual(features["A"]["quality_issue_count"], 3)
        self.assertEqual(features["B"]["quality_issue_count"], 1)
        self.assertEqual(features["C"]["has_quality_issue"], 0)

    def test_team_labels_agree_across_reports(self) -> None:
        for request_id, team in (("null", None), ("empty", ""),
                                 ("spaces", "   "), ("padded", " Alpha ")):
            self.add_request(request_id, team=team, received_documents=1)
        expected = {"null": "Unassigned", "empty": "Unassigned",
                    "spaces": "Unassigned", "padded": "Alpha"}
        for name in ("request_features", "review_queue"):
            with self.subTest(report=name):
                self.assertEqual(
                    {row["request_id"]: row["team"] for row in self.query(name)}, expected
                )
        self.assertEqual(
            {row["team"]: row["total_requests"] for row in self.query("team_summary")},
            {"Unassigned": 3, "Alpha": 1},
        )
        self.assertEqual(self.query("overview")[0]["requests_without_team"], 3)

    def test_review_queue_priority_ties_and_limit(self) -> None:
        self.add_request("overdue-only", due_on="2026-09-29")
        self.add_request("quality", team=None, received_documents=1)
        self.add_request("earlier", due_on="2026-09-10", team=None)
        self.add_request("later-A", due_on="2026-09-20", team=None)
        self.add_request("later-B", due_on="2026-09-20", team=None)
        self.add_request("clean")
        for number in range(51):
            self.add_request(f"low-{number:03}", team=None)

        queue = self.query("review_queue")
        identifiers = [row["request_id"] for row in queue]
        self.assertEqual(len(queue), 50)
        self.assertEqual(identifiers[:5],
                         ["earlier", "later-A", "later-B", "quality", "overdue-only"])
        self.assertEqual(identifiers[5:], [f"low-{number:03}" for number in range(45)])
        self.assertNotIn("clean", identifiers)


if __name__ == "__main__":
    unittest.main()
