import logging
import time

from contextvars import ContextVar
from dataclasses import dataclass
from datetime import date
from logging.handlers import RotatingFileHandler
from pathlib import Path

run_id_context = ContextVar(
    "run_id",
    default="-",
)

@dataclass
class PipelineMetrics:
    requested_start: date | None = None
    requested_end: date | None = None
    
    records_received: int = 0
    records_validated: int = 0
    records_loaded: int = 0
    
class RunIdFilter(logging.Filter):
    def filter(self, record):
        record.run_id = run_id_context.get()
        return True
    
def configure_logging(log_dir: Path):
    
    log_dir.mkdir(
        parents=True,
        exist_ok=True,
    )
    
    formatter = logging.Formatter(
        fmt =( 
            "%(asctime)sZ "
            "%(levelname)s "
            "[%(name)s] "
            "[run_id=%(run_id)s] "
            "%(message)s"
        ),    
        datefmt = "%Y-%m-%dT%H:%M:%S",    
    )
    
    formatter.converter = time.gmtime
    
    file_handler = RotatingFileHandler(
        log_dir / "daily.log",
        maxBytes=5 * 1024 *1024,
        backupCount=3,
        encoding="utf-8",
    )
    
    console_handler = logging.StreamHandler()
    
    for handler in (
        file_handler,
        console_handler,
    ):
        handler.setFormatter(formatter)
        handler.addFilter(RunIdFilter())
        
    logging.basicConfig(
        level=logging.INFO,
        handlers=[
            file_handler,
            console_handler,
        ],
        force=True,
    )
    