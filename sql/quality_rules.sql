-- A request may fail more than one rule, so counts should not be added together.
WITH duplicate_references AS (
    SELECT reference_code
    FROM requests
    GROUP BY reference_code
    HAVING COUNT(*) > 1
)
SELECT 'duplicate_reference' AS rule, COUNT(*) AS affected_requests
FROM requests
WHERE reference_code IN (SELECT reference_code FROM duplicate_references)
UNION ALL
SELECT 'missing_team', COUNT(*)
FROM requests
WHERE team IS NULL OR TRIM(team) = ''
UNION ALL
SELECT 'incomplete_documents', COUNT(*)
FROM requests
WHERE received_documents < required_documents
UNION ALL
SELECT 'due_before_opened', COUNT(*)
FROM requests
WHERE due_on < opened_on
UNION ALL
SELECT 'status_date_conflict', COUNT(*)
FROM requests
WHERE (status = 'closed' AND closed_on IS NULL)
   OR (status = 'open' AND closed_on IS NOT NULL)
ORDER BY affected_requests DESC, rule;
