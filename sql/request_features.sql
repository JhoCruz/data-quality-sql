-- One row per request, including every review flag. Useful as a BI input table.
WITH duplicate_references AS (
    SELECT reference_code
    FROM requests
    GROUP BY reference_code
    HAVING COUNT(*) > 1
),
flags AS (
    SELECT
        request_id, reference_code, opened_on, due_on, closed_on, status,
        COALESCE(NULLIF(TRIM(team), ''), 'Unassigned') AS team,
        required_documents, received_documents,
        CASE WHEN reference_code IN (SELECT reference_code FROM duplicate_references)
             THEN 1 ELSE 0 END AS duplicate_reference,
        CASE WHEN team IS NULL OR TRIM(team) = '' THEN 1 ELSE 0 END AS missing_team,
        CASE WHEN received_documents < required_documents THEN 1 ELSE 0 END
             AS incomplete_documents,
        CASE WHEN due_on < opened_on THEN 1 ELSE 0 END AS due_before_opened,
        CASE WHEN (status = 'closed' AND closed_on IS NULL)
                    OR (status = 'open' AND closed_on IS NOT NULL)
             THEN 1 ELSE 0 END AS status_date_conflict,
        CASE WHEN status = 'open' AND due_on < :cutoff AND due_on >= opened_on
             THEN 1 ELSE 0 END AS overdue_open
    FROM requests
)
SELECT
    request_id, reference_code, opened_on, due_on, closed_on, status, team,
    required_documents, received_documents,
    duplicate_reference, missing_team, incomplete_documents,
    due_before_opened, status_date_conflict, overdue_open,
    duplicate_reference + missing_team + incomplete_documents
        + due_before_opened + status_date_conflict AS quality_issue_count,
    CASE WHEN duplicate_reference + missing_team + incomplete_documents
                   + due_before_opened + status_date_conflict > 0
         THEN 1 ELSE 0 END AS has_quality_issue
FROM flags
ORDER BY request_id;
