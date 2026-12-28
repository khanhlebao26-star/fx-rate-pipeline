from load_rates import get_connection


def start_run(run_id):

    sql = """
        INSERT INTO pipeline_runs (
            run_id,
            mode,
            status
        )
        VALUES (
            %s,
            %s,
            'RUNNING'
        );
    """

    with get_connection() as conn:

        conn.execute(
            sql,
            (
                run_id,
                "incremental+reconciliation",
            ),
        )


def finish_run(
    run_id,
    status,
    metrics,
    duration_seconds,
    error_message=None,
):

    if status not in {"SUCCESS", "FAILED"}:
        raise ValueError(
            f"Trạng thái kết thúc không hợp lệ: {status}"
        )

    sql = """
        UPDATE pipeline_runs
        SET
            status = %s,
            finished_at = NOW(),
            duration_seconds = %s,
            requested_start = %s,
            requested_end = %s,
            records_received = %s,
            records_validated = %s,
            records_loaded = %s,
            error_message = %s
        WHERE run_id = %s
            AND status = 'RUNNING';
    """

    with get_connection() as conn:

        cursor = conn.execute(
            sql,
            (
                status,
                duration_seconds,
                metrics.requested_start,
                metrics.requested_end,
                metrics.records_received,
                metrics.records_validated,
                metrics.records_loaded,
                error_message,
                run_id,
            ),
        )

        if cursor.rowcount != 1:
            raise RuntimeError(
                f"Không cập nhật được pipeline run {run_id}"
            )