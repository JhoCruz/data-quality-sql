-- One-row overview of the fixed dataset snapshot; cutoff only changes overdue counts.
WITH duplicate_references AS (
    SELECT reference_code
    FROM requests
    GROUP BY reference_code
    HAVING COUNT(*) > 1
)
SELECT
    COUNT(*) AS total_requests,
    SUM(CASE WHEN status = 'open' THEN 1 ELSE 0 END) AS open_requests,
    SUM(CASE WHEN status = 'closed' THEN 1 ELSE 0 END) AS closed_requests,
    SUM(CASE WHEN status = 'open' AND due_on < :cutoff
                  AND due_on >= opened_on THEN 1 ELSE 0 END) AS overdue_open_requests,
    SUM(CASE WHEN received_documents < required_documents THEN 1 ELSE 0 END)
        AS incomplete_document_requests,
    SUM(CASE WHEN team IS NULL OR TRIM(team) = '' THEN 1 ELSE 0 END)
        AS requests_without_team,
    SUM(CASE WHEN reference_code IN (SELECT reference_code FROM duplicate_references)
                 OR team IS NULL OR TRIM(team) = ''
                 OR received_documents < required_documents
                 OR due_on < opened_on
                 OR (status = 'closed' AND closed_on IS NULL)
                 OR (status = 'open' AND closed_on IS NOT NULL)
             THEN 1 ELSE 0 END) AS requests_with_quality_issue,
    (SELECT COUNT(*) FROM duplicate_references) AS duplicate_reference_groups
FROM requests;
