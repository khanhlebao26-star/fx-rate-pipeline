import os

import psycopg
from dotenv import load_dotenv
from datetime import datetime, timezone
from decimal import Decimal
import argparse
from fetch_rates import fetch_rates, parse_iso_date

def get_connection():
    load_dotenv()
    
    return psycopg.connect(
        host="localhost",
        port=5434,
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
    )
    
def upsert_rates(rates):
    if not rates:
        return 0
    
    fetched_at = datetime.now(timezone.utc)
    
    records = [
        (
            row["date"],
            row["base"],
            row["quote"],
            Decimal(str(row["rate"])),
            fetched_at,
            "Frankfurter (ECB)",
        )
        for row in rates
    ]    
    
    sql = """
        INSERT INTO fx_rates (
            rate_date,
            base_currency,
            quote_currency,
            rate,
            fetched_at,
            source
        )
        VALUES (%s, %s, %s, %s, %s, %s)
        ON CONFLICT (
            rate_date,
            base_currency,
            quote_currency
        )
        DO UPDATE SET 
            rate = EXCLUDED.rate,
            fetched_at = EXCLUDED.fetched_at,
            source = EXCLUDED.source;
    """
    
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.executemany(sql, records)
    
    return len(records)

def main():
    parser = argparse.ArgumentParser(
        description="Nạp tỷ giá vào PostgreSQL."
    )
    
    parser.add_argument(
        "--from-date",
        type=parse_iso_date,
        help="Ngày bắt đầu, định dạng YYYY-MM-DD.",
    )
    
    parser.add_argument(
        "--to-date",
        type=parse_iso_date,
        help="Ngày kết thúc, định dạng YYYY-MM-DD",
    )
    
    args = parser.parse_args()
    
    if (args.from_date is None) != (args.to_date is None):
        parser.error("Cần nhập cả --from-date và --to-date.")
        
    if args.from_date is not None and args.from_date > args.to_date:
            parser.error("Ngày bắt đầu phải trước hoặc bằng ngày kết thúc.")
            
    rates = fetch_rates(args.from_date, args.to_date)
    
    if not rates:
        print("Không có tỷ giá để nạp.")
        return
    
    loaded_count = upsert_rates(rates)
    
    print(f"Đã nạp hoặc cập nhật: {loaded_count} tỷ giá.")
    
            
if __name__ == "__main__":
    main()