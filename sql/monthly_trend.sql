-- Opening-month cohort; closed_requests means currently closed, not closed that month.
SELECT
    SUBSTR(opened_on, 1, 7) AS opened_month,
    COUNT(*) AS opened_requests,
    SUM(CASE WHEN status = 'closed' THEN 1 ELSE 0 END) AS currently_closed_requests
FROM requests
GROUP BY SUBSTR(opened_on, 1, 7)
ORDER BY opened_month;
