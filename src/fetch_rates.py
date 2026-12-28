# gọi API lấy tỷ giá, kiếm tra dữ liệu nhận được, rồi in ra màn hình

import argparse
from datetime import date, datetime, timezone
import math
import logging
import requests
import time
from email.utils import parsedate_to_datetime

API_URL = "https://api.frankfurter.dev/v2/providers/ecb/rates"
BASE_CURRENCY = "EUR"
QUOTE_CURRENCIES = ["USD", "GBP", "JPY"]

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 3
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}

def parse_iso_date(value):
    """Đổi chuối YYYY-MM-DD thành ngày; báo lỗi rõ ràng nếu sai định dạng."""
    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError(
            f"Ngày '{value}' không đúng định dạng YYYY--MM-DD"
        ) from error
        
def get_with_retry(url, *, params, timeout=30):
    for attempt in range(1, MAX_ATTEMPTS + 1):
        retry_after = None

        try:
            response = requests.get(
                url,
                params=params,
                timeout=timeout,
            )

            response.raise_for_status()

            return response

        except requests.exceptions.SSLError:
            logger.error("Lỗi TLS khi gọi API")
            raise

        except requests.exceptions.HTTPError as error:
            response = error.response

            if (
                response is None
                or response.status_code not in RETRYABLE_STATUS_CODES
            ):
                logger.error("Lỗi HTTP không retry: %s", error)
                raise

            last_error = error
            retry_after = response.headers.get("Retry-After")

        except (
            requests.exceptions.Timeout,
            requests.exceptions.ConnectionError,
        ) as error:
            last_error = error

        if attempt == MAX_ATTEMPTS:
            logger.error(
                "Gọi API thất bại sau %s lần thử: %s",
                attempt,
                last_error,
            )
            raise last_error

        delay = 2 ** attempt

        if retry_after is not None:
            server_delay = parse_retry_after(retry_after)

            if server_delay is not None:
                delay = max(delay, server_delay)

        if delay > 60:
            logger.error(
                "Thời gian chờ vượt giới hạn 60 giây: %s",
                delay,
            )
            raise last_error

        logger.warning(
            "API lỗi lần %s/%s. Thử lại sau %s giây. Lỗi %s",
            attempt,
            MAX_ATTEMPTS,
            delay,
            last_error,
        )

        time.sleep(delay)

def parse_retry_after(value):
    value = value.strip()

    try:
        if value.isascii() and value.isdigit():
            return int(value)

        retry_time = parsedate_to_datetime(value)

        if retry_time.tzinfo is None:
            retry_time = retry_time.replace(tzinfo=timezone.utc)

        seconds = (
            retry_time - datetime.now(timezone.utc)
        ).total_seconds()

        return max(0, seconds)

    except (ValueError, TypeError, OverflowError):
        return None

def fetch_rates(start_date=None, end_date=None, *, metrics=None):
    """Lấy tỷ giá mới nhất hoặc tỷ giá trong khoảng ngày."""
    params = {
        "base": BASE_CURRENCY,
        "quotes": ",".join(QUOTE_CURRENCIES),
    }
    
    if start_date is not None and end_date is not None:
        if start_date > end_date:
            raise ValueError("Ngày bắt đầu phải trước hoặc bằng ngày kết thúc.")
        
        params["from"] = start_date.isoformat()
        params["to"] = end_date.isoformat()
    elif start_date is not None or end_date is not None:
        raise ValueError("Cần nhập cả ngày bắt đầu và ngày kết thúc.")
    
    response = get_with_retry(API_URL, params=params, timeout=30)
    
    rows = response.json()
    
    if not isinstance(rows, list):
        raise ValueError("API không trả về danh sách tỷ giá.")
    
    received_count = len(rows)
    
    if metrics is not None:
        metrics.records_received += received_count
        
    logger.info(
        "API response received: start=%s end=%s rows=%s",
        start_date,
        end_date,
        received_count,
    )
    
    required_fields = {"date", "base", "quote", "rate"}
    
    for row in rows:
        missing_fields = required_fields - row.keys()
        
        if missing_fields:
            raise ValueError(f"Bản ghi thiếu trường bắt buộc: {sorted(missing_fields)}")
        
        date.fromisoformat(row["date"])
        rate = float(row["rate"])
        
        if not math.isfinite(rate) or rate <= 0:
            raise ValueError(f"Tỷ giá không hợp lệ: {row['rate']}")
        
        if row['base'] != BASE_CURRENCY:
            raise ValueError(f"Đồng tiền cơ sở không đúng: {row['base']}")
        
        if row["quote"] not in QUOTE_CURRENCIES:
            raise ValueError(f"Đồng tiền báo giá ngoài danh sách: {row['quote']}")
        
    if start_date is not None and end_date is not None:
        valid_rows = []
        outside_count = 0
        
        for row in rows:
            rate_date = date.fromisoformat(row["date"])
            
            if start_date <= rate_date <= end_date:
                valid_rows.append(row)
            else:
                outside_count += 1
                
        if outside_count > 0:
            logger.warning(
                "Loại %s dòng ngoài khoảng %s đến %s",
                outside_count,
                start_date,
                end_date,
            )
            
        rows = valid_rows
    
    seen_keys = set()
    
    for row in rows:
        key = (
            row["date"],
            row["base"],
            row["quote"],
        )
        
        # print("Đang kiểm tra:", key)
        # print("Các khóa đã gặp:", seen_keys)
        
        if key in seen_keys:
            raise ValueError(f"API trả về khóa trùng: {key}")
        
        seen_keys.add(key)
        
    quotes_by_date = {}
    
    for row in rows:
        rate_date = row["date"]
        quote = row["quote"]
        
        if rate_date not in quotes_by_date:
            quotes_by_date[rate_date] = set()
        
        quotes_by_date[rate_date].add(quote)
    
    expected_quotes = set(QUOTE_CURRENCIES)
    
    for rate_date, actual_quotes in quotes_by_date.items():
        missing_quotes = expected_quotes - actual_quotes
        
        if missing_quotes:
            raise ValueError(
                f"Ngày {rate_date} thiếu tỷ giá: {sorted(missing_quotes)}"
            )
    
    if metrics is not None:
        metrics.records_validated += len(rows)
        
    logger.info(
        "API validation completed: start=%s end=%s "
        "received=%s validated=%s",
        start_date,
        end_date,
        received_count,
        len(rows),
    )
    
    return rows
    
def main():
    parser = argparse.ArgumentParser(
        description="Lấy tỷ giá mới nhất hoặc tỷ giá lịch sử từ Frankfurter."
    )
    parser.add_argument(
        "--from-date",
        type=parse_iso_date,
        help="Ngày bắt đầu, định dạng YYYY-MM-DD.",
    )
    parser.add_argument(
        "--to-date",
        type=parse_iso_date,
        help="Ngày kết thúc, định dạng YYYY-MM-DD.",
    )
    
    args = parser.parse_args()
    if (args.from_date is None) != (args.to_date is None):
        parser.error("Cần nhập cả --from-date và --to-date.")
    
    rates = fetch_rates(args.from_date, args.to_date)
    
    if not rates:
        print("API không trả về tỷ giá nào trong khoảng ngày này.")
        return
    
    print(f"Nhận được {len(rates)} tỷ giá:")
    
    for row in rates:
        print(
            f"{row['date']} | "
            f"{row['base']} -> {row['quote']} | "
            f"{row['rate']}"
        )
        

if __name__ == "__main__":
    main()