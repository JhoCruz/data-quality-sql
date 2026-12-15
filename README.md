# Back-Office Data Quality with SQL

![Reproducible SQL checks turn operational data into a review queue](docs/images/project-banner.svg)

[![Tests](https://github.com/JhoCruz/data-quality-sql/actions/workflows/tests.yml/badge.svg)](https://github.com/JhoCruz/data-quality-sql/actions/workflows/tests.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB.svg)](https://www.python.org/)
[![SQLite](https://img.shields.io/badge/database-SQLite-4169A1.svg)](https://www.sqlite.org/)

SQL checks and reports for a back-office request queue. The project loads **240 fictional requests** into SQLite, identifies overdue cases and inconsistent records, and exports a queue for review. No personal, employer, or production data is included.

[Português](README.pt-BR.md) · [Run locally](#run-it) · [Dashboard](#dashboard-preview) · [Results](docs/findings.md) · [Tests](tests/)

| Dataset | Engine | Outputs |
| --- | --- | --- |
| 240 synthetic requests | SQLite + Python standard library | 6 CSVs, a summary, and an offline dashboard |

## Run it

Run this command from the repository root with **Python 3.10 or newer**. It uses the included CSV and the Python standard library.

```bash
python run.py --overdue-cutoff 2026-09-30
```

`run.py` writes six CSV reports, `summary.md`, and self-contained dashboards to `reports/`: `dashboard.html` in English and `dashboard.pt-BR.html` in Portuguese. Open either HTML file in a browser to inspect the charts and search the review queue. You can change the overdue threshold with `--overdue-cutoff YYYY-MM-DD` or choose another report folder with `--output-dir PATH`.

To regenerate the input CSV and run the tests, use the following commands.

```bash
python scripts/generate_data.py
python -m unittest discover -s tests -v
```

The tests are configured to run on Linux with Python 3.10 and on Windows with Python 3.14. [GitHub Actions workflow](.github/workflows/tests.yml)

## Dashboard preview

![Sample dashboard with four workload indicators and two charts showing quality checks and requests opened by month](docs/dashboard-preview.jpg)

Save a local copy of the [example dashboard](docs/dashboard.html) and open the HTML file in a browser to search the review queue.

## Business question

An operations team needs to know which requests are overdue, which records have incomplete information, and which cases should be investigated first. The project answers those questions with transparent SQL rules rather than silently modifying records.

## What the SQL does

| File | Output |
| --- | --- |
| [`overview.sql`](sql/overview.sql) | Workload, overdue requests, incomplete documents, missing ownership, duplicate reference groups |
| [`quality_rules.sql`](sql/quality_rules.sql) | Number of requests affected by each quality rule |
| [`review_queue.sql`](sql/review_queue.sql) | Up to 50 flagged requests ordered by the number of flags (including overdue), then overdue status, due date, and request ID |
| [`monthly_trend.sql`](sql/monthly_trend.sql) | Requests grouped by opening month and how many are currently closed |
| [`team_summary.sql`](sql/team_summary.sql) | Workload and overdue backlog by assigned team |
| [`request_features.sql`](sql/request_features.sql) | One row per request with all quality flags, ready for a BI import |

The database table and indexes are defined in [`schema.sql`](sql/schema.sql). The input is generated with a fixed random seed by [`generate_data.py`](scripts/generate_data.py), so anyone can reproduce the same dataset.

## Sample results

For the fictional dataset on **2026-09-30**, the report shows:

| Metric | Result |
| --- | ---: |
| Total requests | 240 |
| Open requests | 158 |
| Overdue open requests | 138 |
| Requests with incomplete documents | 21 |
| Requests without a team | 14 |
| Requests with at least one quality issue | 64 |
| Duplicate reference groups | 10 |

Other quality rules identify 5 requests whose due date precedes their opening date and 7 whose status conflicts with the closure date. Rule counts overlap; adding them would overstate the number of affected requests. The full outputs are generated locally in `reports/`.

The [snapshot findings](docs/findings.md) explain the overlap between quality issues and overdue work, and trace the first four requests in the review queue.

## How to use the reports

The overview describes the workload; `quality_rules.csv` reveals where the data needs attention; `review_queue.csv` gives an investigation list; `team_summary.csv` helps compare backlogs. `request_features.csv` contains all 240 requests and their review flags for a BI import. The HTML dashboard presents the query results offline. The HTML dashboard is not a Power BI file.

## Assumptions and limits

- This dataset is a **fixed snapshot dated 2026-09-30**. The cutoff option changes only the overdue calculation, not the recorded statuses or monthly counts. It does not reconstruct historical request statuses.
- An open request is overdue when its due date is **before** the chosen cutoff. A due date equal to the cutoff is not overdue.
- Invalid due dates (before opening) are flagged by a separate quality rule and excluded from the overdue count.
- A repeated reference code is a possible duplicate, not proof that two requests are the same. The project never merges or deletes records.
- The review queue is limited to 50 records. It is a prioritized sample, not an exhaustive export of all flags.
- The monthly query groups by **opening month**. “Currently closed” means closed when the dataset was generated; it does not mean closed during that month.
- The examples are intentionally seeded with errors to demonstrate the checks. These results do not estimate the quality of any real organization’s data.
