"""Create a reproducible fictional operations dataset. No real people or employer data."""
from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "requests.csv"
SEED = 20260930
COUNT = 240
AS_OF = date(2026, 9, 30)
FIELDS = (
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


def make_rows() -> list[dict[str, str | int]]:
    rng = random.Random(SEED)
    rows: list[dict[str, str | int]] = []
    start = date(2026, 7, 1)
    for number in range(1, COUNT + 1):
        opened = start + timedelta(days=rng.randrange(0, 86))
        due = opened + timedelta(days=rng.randrange(5, 21))
        if number % 41 == 0:
            due = opened - timedelta(days=1)

        status = "closed" if number % 3 == 0 else "open"
        closed: date | None = None
        if status == "closed":
            closed = opened + timedelta(days=rng.randint(1, min(28, (AS_OF - opened).days)))
        if number % 53 == 0:
            status, closed = "closed", None
        if number % 67 == 0:
            status = "open"
            closed = opened + timedelta(days=2)

        required = rng.choice((2, 3, 4))
        received = required - 1 if number % 11 == 0 else required
        rows.append(
            {
                "request_id": f"REQ-{number:04d}",
                "reference_code": (
                    f"REF-{number - 1:04d}" if number % 23 == 0 else f"REF-{number:04d}"
                ),
                "opened_on": opened.isoformat(),
                "due_on": due.isoformat(),
                "closed_on": closed.isoformat() if closed else "",
                "status": status,
                "team": "" if number % 17 == 0 else rng.choice(("Alpha", "Beta", "Gamma")),
                "required_documents": required,
                "received_documents": received,
            }
        )
    return rows


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(make_rows())
    print(f"Wrote {COUNT} fictional records to {OUTPUT}")


if __name__ == "__main__":
    main()
