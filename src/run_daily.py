from contextlib import redirect_stdout, redirect_stderr
from datetime import datetime, timezone
from pathlib import Path
import traceback

from incremental import run_incremental
from reconciliation import run_reconciliation

def run_daily():
    project_dir = Path(__file__).resolve().parent.parent
    
    log_dir = project_dir / "logs"
    log_dir.mkdir(exist_ok=True)
    
    log_file = log_dir / "daily.log"
    
    with log_file.open("a", encoding="utf-8") as log:
        print(f"\nBắt đầu: {datetime.now(timezone.utc)}", file=log)
        
        try:
            with redirect_stdout(log), redirect_stderr(log):
                run_incremental()
                run_reconciliation()
            
            print("Pipeline hoàn thành.", file=log)
            return 0
        except Exception:
            traceback.print_exc(file=log)
            print("Pipeline thất bại.", file=log)
            return 1
        
if __name__ == "__main__":
    raise SystemExit(run_daily())