CREATE TABLE IF NOT EXISTS events (
    event_id VARCHAR(32) PRIMARY KEY,
    event_type VARCHAR(64) NOT NULL,
    event_time DATETIME(6) NOT NULL,
    session_id VARCHAR(32) NOT NULL,
    user_id VARCHAR(32) NOT NULL,
    course_id VARCHAR(64) NOT NULL,
    page_stay_seconds INT NULL,
    preview_watch_seconds INT NULL,
    price INT NULL,
    error_code VARCHAR(64) NULL,
    error_stage VARCHAR(64) NULL
);
