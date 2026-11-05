-- Team workload in the fixed snapshot; cutoff only changes overdue backlog.
SELECT
    COALESCE(NULLIF(TRIM(team), ''), 'Unassigned') AS team,
    COUNT(*) AS total_requests,
    SUM(CASE WHEN status = 'open' THEN 1 ELSE 0 END) AS open_requests,
    SUM(CASE WHEN status = 'open' AND due_on < :cutoff
                  AND due_on >= opened_on THEN 1 ELSE 0 END) AS overdue_open_requests,
    SUM(CASE WHEN received_documents < required_documents THEN 1 ELSE 0 END)
        AS incomplete_document_requests
FROM requests
GROUP BY COALESCE(NULLIF(TRIM(team), ''), 'Unassigned')
ORDER BY overdue_open_requests DESC, team;
