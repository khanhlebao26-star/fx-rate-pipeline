from datetime import date, timedelta

from fetch_rates import (
    BASE_CURRENCY,
    QUOTE_CURRENCIES,
    fetch_rates
)
from incremental import last_completed_date
from load_rates import get_connection, upsert_rates
import logging

logger = logging.getLogger(__name__)

TARGET_CLOSURES = {
    2026: {
        date(2026, 1, 1),
        date(2026, 4, 3),
        date(2026, 4, 6),
        date(2026, 5, 1),
        date(2026, 12, 25),
        date(2026, 12, 26),
    },
    2027: {
        date(2027, 1, 1),
        date(2027, 3, 26),
        date(2027, 3, 29),
        date(2027, 5, 1),
        date(2027, 12, 25),
        date(2027, 12, 26),
    },
}

def expected_publication_dates(start_date, end_date):
    if start_date > end_date:
        raise ValueError("Khoảng ngày không hợp lệ.")
    
    expected_dates = set()
    day = start_date
    
    while day <= end_date:
        if day.year not in TARGET_CLOSURES:
            raise ValueError(
                f"Chưa có lịch TARGET cho năm {day.year}."
            )
            
        is_weekday = day.weekday() < 5
        is_closed = day in TARGET_CLOSURES[day.year]
        
        if is_weekday and not is_closed:
            expected_dates.add(day)
            
        day += timedelta(days=1)
        
    return expected_dates

def get_existing_keys(start_date, end_date):
    sql = """
        SELECT rate_date, quote_currency
        FROM fx_rates
        WHERE base_currency = %s
            AND quote_currency = ANY(%s)
            AND rate_date BETWEEN %s AND %s;
    """
    
    with get_connection() as conn:
        rows = conn.execute(
            sql,
            (
                BASE_CURRENCY,
                QUOTE_CURRENCIES,
                start_date,
                end_date,
            ),
        ).fetchall()
        
    return set(rows)
    
def find_missing_dates(start_date, end_date, existing_keys):
    expected_dates = expected_publication_dates(
        start_date,
        end_date,
    )
    
    return sorted(
        day
        for day in expected_dates
        if any(
            (day, quote) not in existing_keys
            for quote in QUOTE_CURRENCIES
        )
    )
    
def run_reconciliation(end_date=None, window_days=30, *, metrics=None):
    if window_days < 1:
        raise ValueError("window_days phải >= 1")
    
    if end_date is None:
        end_date = last_completed_date()
        
    start_date = end_date - timedelta(days=window_days - 1)
    
    logger.info(
        "Reconciliation started: start=%s end=%s",
        start_date,
        end_date,
    )
    
    existing_keys = get_existing_keys(start_date, end_date)
    
    missing_dates = find_missing_dates(
        start_date,
        end_date,
        existing_keys,
    )
    
    logger.info(
        "Reconciliation missing dates=%s",
        len(missing_dates),
    )
    
    if not missing_dates:
        logger.info(
            "Reconciliation completed: no missing dates"
        )
        return 0
    
    pending_rates = []
    
    for day in missing_dates:
        logger.info(
            "Backfill requested: date=%s",
            day,
        )
        
        if metrics is None:
            rates = fetch_rates(day, day)
        else:
            rates = fetch_rates(
                day,
                day,
                metrics=metrics,
            )
        
        if not rates:
            raise RuntimeError(
                f"API không trả tỷ giá cho ngày {day}."
            )
            
        pending_rates.extend(rates)
        
    loaded_count = upsert_rates(pending_rates)
    
    if metrics is not None:
        metrics.records_loaded += loaded_count
        
    logger.info(
        "Reconciliation upsert completed: rows=%s",
        loaded_count,
    )
        
    remaining_keys = get_existing_keys(start_date, end_date)
    
    remaining_dates = find_missing_dates(
        start_date,
        end_date,
        remaining_keys,
    )
    
    if remaining_dates:
        raise RuntimeError(
            f"Vẫn còn ngày thiếu sau backfill: "
            f"{remaining_dates}"
        )
    
    logger.info(
        "Reconciliation completed: rows=%s",
        loaded_count,
    )
        
    return loaded_count