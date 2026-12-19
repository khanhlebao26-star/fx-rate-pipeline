# gọi API lấy tỷ giá, kiếm tra dữ liệu nhận được, rồi in ra màn hình

import argparse
from datetime import date
import math

import requests

API_URL = "https://api.frankfurter.dev/v2/providers/ecb/rates"
BASE_CURRENCY = "EUR"
QUOTE_CURRENCIES = ["USD", "GBP", "JPY"]

def parse_iso_date(value):
    """Đổi chuối YYYY-MM-DD thành ngày; báo lỗi rõ ràng nếu sai định dạng."""
    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError(
            f"Ngày '{value}' không đúng định dạng YYYY--MM-Đ"
        ) from error

def fetch_rates(start_date=None, end_date=None):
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
    
    response = requests.get(API_URL, params=params, timeout=30)
    response.raise_for_status()
    
    rows = response.json()
    
    if not isinstance(rows, list):
        raise ValueError("API không trả về danh sách tỷ giá.")
    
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
            rows = [
                row
                for row in rows
                if start_date <= date.fromisoformat(row["date"]) <= end_date
            ]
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