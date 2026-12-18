# gọi API lấy tỷ giá, kiếm tra dữ liệu nhận được, rồi in ra màn hình

from datetime import date
import math

import requests

API_URL = "https://api.frankfurter.dev/v2/rates"
BASE_CURRENCY = "EUR"
QUOTE_CURRENCIES = ["USD", "GBP", "JPY"]

def fetch_latest_rates():
    """Lấy tỷ giá mới nhất từ EUR sang các đồng tiền đã chọn."""
    params = {
        "base": BASE_CURRENCY,
        "quotes": ",".join(QUOTE_CURRENCIES),
    }
    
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
        
    return rows
    
def main():
    rates = fetch_latest_rates()
    
    if not rates:
        print("API không trả về tỷ giá nào.")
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