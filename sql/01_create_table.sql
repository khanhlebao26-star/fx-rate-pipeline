CREATE TABLE IF NOT EXISTS fx_rates (
    rate_date DATE NOT NULL,
    -- ngày mà tỷ giá áp dụng
    base_currency CHAR(3) NOT NULL,
    -- mã đồng tiền cơ sở
    quote_currency CHAR(3) NOT NULL,
    -- mã đồng tiền được báo giá
    rate numeric(
        --lưu tỷ giá với phần thập phân, tránh dùng số nguyên
        20,
        10
    ) NOT NULL CHECK (
        rate > 0
    ),
    fetched_at timestamptz NOT NULL DEFAULT now(),
    -- thời điểm chương trình tải dữ liệu, có thông tin múi giờ
    source text NOT NULL DEFAULT 'Frankfurter',
    -- ghi nguồn dữ liệu
    primary key (
        rate_date,
        base_currency,
        quote_currency
    )
);
