# Snapshot findings

Dataset and overdue cutoff: **2026-09-30**. All 240 requests are fictional, with deliberately introduced errors. These figures describe the example dataset, not a real operation.

## Workload and data quality

- **138 of 158 open requests are overdue (87.3%).** Four open requests have a due date before their opening date; they are flagged separately and excluded from the overdue count.
- **64 of 240 requests have at least one quality issue (26.7%).** This count excludes overdue status by itself. A late request can still have complete, internally consistent data.
- **10 repeated reference groups affect 20 requests.** A shared reference calls for investigation; it does not establish that the requests should be merged.
- **8 overdue requests have no assigned team.** The team report makes this ownership gap visible alongside the named teams.

There are **169 distinct requests with a quality issue, an overdue flag, or both**. Of these, 33 have both: `64 + 138 - 33 = 169`. The review queue includes 50, leaving 119 flagged requests outside that limited view. The full `request_features.csv` export retains every request and its flags.

## Why these requests come first

The queue counts each quality flag and the overdue flag equally. It sorts by total flags, then overdue status, earlier due date, and request ID.

| Request | Due date | Flags | Reason for review |
| --- | --- | ---: | --- |
| REQ-0022 | 2026-07-19 | 3 | Repeated reference, incomplete documents, overdue |
| REQ-0068 | 2026-07-26 | 3 | Repeated reference, missing team, overdue |
| REQ-0187 | 2026-09-21 | 3 | Missing team, incomplete documents, overdue |
| REQ-0119 | 2026-07-15 | 2 | Missing team, overdue |

REQ-0119 has an earlier due date than the first three requests, but fewer flags. This is a consequence of the chosen ordering: multiple issues take priority over age alone. The ranking is a transparent starting rule, not a validated severity model.

For these examples, review would involve checking the repeated references, identifying the responsible team, and confirming the missing documents. The reports do not change the underlying records.

## Reproduce

From the project root:

```bash
python scripts/generate_data.py
python run.py --overdue-cutoff 2026-09-30
```

The figures come from `overview.csv`, `quality_rules.csv`, `team_summary.csv`, `review_queue.csv`, and `request_features.csv` in the generated `reports/` folder. The SQL rules are listed in the [project README](../README.md#what-the-sql-does).
