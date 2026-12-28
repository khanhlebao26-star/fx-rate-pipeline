CREATE TABLE IF NOT EXISTS pipeline_runs (
    run_id uuid primary key,
    MODE text NOT NULL,
    status text NOT NULL CHECK (
        status IN (
            'RUNNING',
            'SUCCESS',
            'FAILED'
        )
    ),
    started_at timestamptz NOT NULL DEFAULT now(),
    finished_at timestamptz,
    duration_seconds DOUBLE PRECISION,
    requested_start DATE,
    requested_end DATE,
    records_received bigint NOT NULL DEFAULT 0 CHECK (
        records_received >= 0
    ),
    records_validated bigint NOT NULL DEFAULT 0 CHECK (
        records_validated >= 0
    ),
    records_loaded bigint NOT NULL DEFAULT 0 CHECK (
        records_loaded >= 0
    ),
    error_message text
);
CREATE INDEX IF NOT EXISTS idx_pipeline_runs_started_at
ON pipeline_runs (
    started_at DESC
);
