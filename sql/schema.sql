-- Generic fictional back-office requests. Dates use ISO 8601 text.
CREATE TABLE requests (
    request_id TEXT PRIMARY KEY,
    reference_code TEXT NOT NULL,
    opened_on TEXT NOT NULL,
    due_on TEXT NOT NULL,
    closed_on TEXT,
    status TEXT NOT NULL CHECK (status IN ('open', 'closed')),
    team TEXT,
    required_documents INTEGER NOT NULL CHECK (required_documents >= 0),
    received_documents INTEGER NOT NULL CHECK (received_documents >= 0)
);

CREATE INDEX idx_requests_reference ON requests(reference_code);
CREATE INDEX idx_requests_status_due ON requests(status, due_on);
