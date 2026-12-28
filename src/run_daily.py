import logging
import time

from pathlib import Path
from uuid import uuid4

from incremental import run_incremental
from reconciliation import run_reconciliation

from observability import (
    PipelineMetrics,
    configure_logging,
    run_id_context,
)

from run_history import (
    start_run,
    finish_run,
)

logger = logging.getLogger(__name__)

def run_daily():
    run_id = uuid4()
    
    token = run_id_context.set(
        str(run_id)
    )
    
    metrics = PipelineMetrics()
    started = time.monotonic()
    registered = False
    
    try:
        logger.info(
            "Pipeline started: "
            "mode=incremental+reconciliation"
        )
        try:
            start_run(run_id)
            registered = True
            run_incremental(
                metrics=metrics
            )
            run_reconciliation(
                metrics=metrics
            )
        except Exception as error:
            duration = time.monotonic() - started
            
            logger.exception(
                "Pipeline failed: "
                "duration_seconds=%.2f "
                "received=%s validated=%s loaded=%s",
                duration,
                metrics.records_received,
                metrics.records_validated,
                metrics.records_loaded,
            )
            
            if registered:
                error_message = (
                    f"{type(error).__name__}: {error}"
                )[:2000]

                try:
                    finish_run(
                        run_id,
                        "FAILED",
                        metrics,
                        duration,
                        error_message,
                    )
                except Exception:
                    logger.exception(
                        "Could not save FAILED status"
                    )
            return 1
        
        duration = time.monotonic() - started
        
        try:
            finish_run(
                run_id,
                "SUCCESS",
                metrics,
                duration,
            )
            
        except Exception:
            logger.exception(
                "Pipeline processing completed, "
                "but SUCCESS status could not be saved"
            )
            
            return 1
        
        logger.info(
            "Pipeline completed: "
            "status=SUCCESS "
            "duration_seconds=%.2f "
            "start=%s end=%s "
            "received=%s validated=%s loaded=%s",
            duration,
            metrics.requested_start,
            metrics.requested_end,
            metrics.records_received,
            metrics.records_validated,
            metrics.records_loaded,
        )
        
        return 0
    
    finally:
        run_id_context.reset(token)
        
if __name__ == "__main__":
    project_dir = Path(
        __file__
    ).resolve().parent.parent
    
    configure_logging(
        project_dir / "logs"
    )
    
    raise SystemExit(
        run_daily()
    )
