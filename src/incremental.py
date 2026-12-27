from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from fetch_rates import (
    BASE_CURRENCY,
    QUOTE_CURRENCIES,
    fetch_rates,
)
from load_rates import get_connection, upsert_rates

def get_latest_rate_date():
    sql = """
        SELECT MAX(rate_date)
        FROM fx_rates
        WHERE base_currency = %s
            AND quote_currency = ANY(%s);
    """
    
    with get_connection() as conn:
        latest_date = conn.execute(
            sql,
            (BASE_CURRENCY, QUOTE_CURRENCIES),
        ).fetchone()[0]
        
    return latest_date

def plan_incremental_range(
    latest_date,
    end_date,
    lookback_days=3,
    bootstrap_days=30,
):
    if lookback_days < 1:
        raise ValueError("lookback_days phải >= 1")
    
    if bootstrap_days < 1:
        raise ValueError("bootstrap_days phải >= 1")
    
    if latest_date is None:
        start_date = end_date - timedelta(
            days=bootstrap_days - 1
        )
        
        return start_date, end_date
    
    if latest_date > end_date + timedelta(days=1):
        raise ValueError(
            "Ngày tỷ giá mới nhất nằm trong tương lai."
        )
        
    anchor_date = min(latest_date, end_date)
    
    start_date = anchor_date - timedelta(
        days=lookback_days - 1
    )
    
    return start_date, end_date

def last_completed_date():
    today = datetime.now(
        ZoneInfo("Europe/Berlin")
    ).date()
    
    return today - timedelta(days=1)
    
def run_incremental(end_date=None):
    if end_date is None:
        end_date = last_completed_date()
        
    latest_date = get_latest_rate_date()
    
    start_date, end_date = plan_incremental_range(
        latest_date=latest_date,
        end_date=end_date,
        lookback_days=3,
        bootstrap_days=30,
    )    
    
    print(f"Ngày gần nhất trong DB: {latest_date}")
    print(f"Khoảng incremental: {start_date} đến {end_date}")
    
    rates = fetch_rates(start_date, end_date)
    
    print(f"Số dòng hợp lệ nhận được: {len(rates)}")
    
    if not rates:
        print(
            "API không trả dữ liệu trong khoảng yêu cầu. "
            "Cần đối chiếu lịch công bố nếu có ngày mong đợi."
        )
        return 0
    
    loaded_count = upsert_rates(rates)
    
    print(f"Số dòng đã insert hoặc update: {loaded_count}")
    
    return loaded_count

if __name__ == "__main__":
    run_incremental()