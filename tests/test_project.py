"""End-to-end checks for the fictional dataset and SQL reports."""
from __future__ import annotations

import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


class ProjectTest(unittest.TestCase):
    def test_report_from_committed_dataset(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            subprocess.run(
                [sys.executable, str(ROOT / "run.py"), "--output-dir", temporary],
                check=True,
                capture_output=True,
                text=True,
            )
            output = Path(temporary)
            overview = read_csv(output / "overview.csv")
            self.assertEqual(len(overview), 1)
            metrics = overview[0]
            self.assertEqual(int(metrics["total_requests"]), 240)
            self.assertEqual(
                int(metrics["open_requests"]) + int(metrics["closed_requests"]), 240
            )
            self.assertGreater(int(metrics["overdue_open_requests"]), 0)
            self.assertGreater(int(metrics["duplicate_reference_groups"]), 0)
            self.assertEqual(int(metrics["requests_with_quality_issue"]), 64)

            rules = {row["rule"]: int(row["affected_requests"])
                     for row in read_csv(output / "quality_rules.csv")}
            self.assertEqual(
                set(rules),
                {"duplicate_reference", "missing_team", "incomplete_documents",
                 "due_before_opened", "status_date_conflict"},
            )
            self.assertTrue(all(count > 0 for count in rules.values()))
            self.assertGreater(len(read_csv(output / "review_queue.csv")), 0)
            self.assertEqual(len(read_csv(output / "monthly_trend.csv")), 3)
            self.assertEqual(len(read_csv(output / "team_summary.csv")), 4)
            features = read_csv(output / "request_features.csv")
            self.assertEqual(len(features), 240)
            self.assertEqual(
                sum(int(row["has_quality_issue"]) for row in features),
                int(metrics["requests_with_quality_issue"]),
            )
            self.assertEqual(
                sum(int(row["overdue_open"]) for row in features),
                int(metrics["overdue_open_requests"]),
            )
            for rule, count in rules.items():
                self.assertEqual(sum(int(row[rule]) for row in features), count)
            self.assertIn("fictional", (output / "summary.md").read_text(encoding="utf-8"))
            dashboard = (output / "dashboard.html").read_text(encoding="utf-8")
            self.assertIn("Priority review queue", dashboard)
            self.assertIn("REQ-0022", dashboard)
            self.assertNotIn("__QUEUE_ROWS__", dashboard)
            self.assertEqual(
                dashboard,
                (ROOT / "docs" / "dashboard.html").read_text(encoding="utf-8"),
            )
            portuguese = (output / "dashboard.pt-BR.html").read_text(encoding="utf-8")
            self.assertIn('<html lang="pt-BR">', portuguese)
            self.assertIn("Fila priorizada para revisão", portuguese)
            self.assertIn("Nenhuma solicitação encontrada.", portuguese)
            self.assertIn('placeholder="Solicitação, referência, equipe ou alerta"', portuguese)
            self.assertNotIn("Priority review queue", portuguese)
            for value in ("240", "158", "138", "64"):
                self.assertIn(f"<strong>{value}</strong>", portuguese)
            for row in read_csv(output / "review_queue.csv"):
                self.assertIn(row["request_id"], portuguese)
            self.assertEqual(
                portuguese,
                (ROOT / "docs" / "dashboard.pt-BR.html").read_text(encoding="utf-8"),
            )

    def test_cutoff_only_changes_overdue_metrics(self) -> None:
        with tempfile.TemporaryDirectory() as earlier, tempfile.TemporaryDirectory() as later:
            for cutoff, output in (("2026-08-01", earlier), ("2026-09-30", later)):
                subprocess.run(
                    [sys.executable, str(ROOT / "run.py"),
                     "--overdue-cutoff", cutoff, "--output-dir", output],
                    check=True, capture_output=True, text=True,
                )
            early = read_csv(Path(earlier) / "overview.csv")[0]
            late = read_csv(Path(later) / "overview.csv")[0]
            self.assertEqual(early["total_requests"], late["total_requests"])
            self.assertEqual(
                early["requests_with_quality_issue"], late["requests_with_quality_issue"]
            )
            self.assertLess(
                int(early["overdue_open_requests"]), int(late["overdue_open_requests"])
            )

    def test_dataset_is_reproducible(self) -> None:
        committed_example = (ROOT / "data" / "requests.csv").read_bytes()
        subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "generate_data.py")],
            check=True,
            capture_output=True,
            text=True,
        )
        first = (ROOT / "data" / "requests.csv").read_bytes()
        self.assertEqual(first, committed_example)
        subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "generate_data.py")],
            check=True,
            capture_output=True,
            text=True,
        )
        self.assertEqual((ROOT / "data" / "requests.csv").read_bytes(), first)

    def test_cutoff_rejects_invalid_or_noncanonical_dates(self) -> None:
        for cutoff in ("20260801", "2026-W31-6", "2026-02-30", "not-a-date"):
            with self.subTest(cutoff=cutoff), tempfile.TemporaryDirectory() as temporary:
                output = Path(temporary) / "reports"
                result = subprocess.run(
                    [sys.executable, str(ROOT / "run.py"),
                     "--overdue-cutoff", cutoff, "--output-dir", str(output)],
                    capture_output=True, text=True,
                )
                self.assertEqual(result.returncode, 2)
                self.assertIn("YYYY-MM-DD", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
