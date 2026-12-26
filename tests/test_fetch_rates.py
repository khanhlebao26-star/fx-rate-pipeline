from datetime import date
from fetch_rates import parse_iso_date
from fetch_rates import fetch_rates
import argparse
import pytest
from unittest.mock import Mock

def test_parse_iso_date_valid():
    result = parse_iso_date("2026-12-16")
    
    assert result == date(2026, 12, 16)
    
def test_parse_iso_date_invalid():
    with pytest.raises(argparse.ArgumentTypeError):
        parse_iso_date("2026-02-30")

@pytest.mark.parametrize(
    "value",
    [
        "2026-02-30",
        "2026-13-01",
        "abc",
        "2026-12-99",
    ],
)

def test_parse_iso_date_invalid_cases(value):
    with pytest.raises(argparse.ArgumentTypeError):
        parse_iso_date(value)
        
def test_fetch_rates_invalid_date_range():
    start_date = date(2026, 12, 18)
    end_date = date(2026, 12, 1)
    
    with pytest.raises(
        ValueError,
        match="Ngày bắt đầu phải trước hoặc bằng ngày kết thúc",
    ):
        fetch_rates(start_date, end_date)
        
def test_fetch_rates_requires_both_dates():
    with pytest.raises(
        ValueError,
        match="Cần nhập cả ngày",
    ):
        fetch_rates(start_date=date(2026, 12, 1))
        
@pytest.fixture
def mock_get(monkeypatch):
    response = Mock()

    response.json.return_value = []

    mocked_get = Mock(return_value=response)

    monkeypatch.setattr(
        "fetch_rates.requests.get",
        mocked_get,
    )

    return mocked_get

def test_fetch_rates_valid_response(mock_get):
    rows = [
        {
            "date": "2026-12-16",
            "base": "EUR",
            "quote": "USD",
            "rate": 1.17,
        },
        {
            "date": "2026-12-16",
            "base": "EUR",
            "quote": "GBP",
            "rate": 0.86,
        },
        {
            "date": "2026-12-16",
            "base": "EUR",
            "quote": "JPY",
            "rate": 180.5,
        }
    ]
    
    mock_get.return_value.json.return_value = rows
    
    result = fetch_rates()
    
    assert result == rows
    mock_get.assert_called_once()
    
@pytest.mark.parametrize(
    "rate",
    [
        0,
        -1.17,
        float("nan"),
        float("inf"),
    ],
)
def test_fetch_rates_invalid_rate(mock_get, rate):
    mock_get.return_value.json.return_value = [
        {
            "date": "2026-12-16",
            "base": "EUR",
            "quote": "USD",
            "rate": rate,
        }
    ]
    
    with pytest.raises(
        ValueError,
        match="Tỷ giá không hợp lệ",
    ):
        fetch_rates()
        
def test_fetch_rates_missing_field(mock_get):
    mock_get.return_value.json.return_value = [
        {
            "date": "2026-12-16",
            "base": "EUR",
            "quote": "USD",
        }
    ]
    
    with pytest.raises(
        ValueError,
        match="Bản ghi thiếu trường bắt buộc",
    ):
        fetch_rates()
        
def test_fetch_rates_duplicate_key(mock_get):
    mock_get.return_value.json.return_value = [
        {
            "date": "2026-12-16",
            "base": "EUR",
            "quote": "USD",
            "rate": 1.17,
        },
        {
            "date": "2026-12-16",
            "base": "EUR",
            "quote": "USD",
            "rate": 1.18,
        },
    ]
    
    with pytest.raises(
        ValueError,
        match="API trả về khóa trùng",
    ):
        fetch_rates()
        
def test_fetch_rates_missing_quote(mock_get):
    mock_get.return_value.json.return_value = [
        {
            "date": "2026-12-16",
            "base": "EUR",
            "quote": "USD",
            "rate": 1.17,
        },
        {
            "date": "2026-12-16",
            "base": "EUR",
            "quote": "GBP",
            "rate": 0.86,
        },
    ]
    
    with pytest.raises(
        ValueError,
        match=r"thiếu tỷ giá.*JPY",
    ):
        fetch_rates()
        
def test_fetch_rates_filters_outside_dates(mock_get):
    rows = [
        {
            "date": "2026-12-15",
            "base": "EUR",
            "quote": "USD",
            "rate": 1.16,
        },
        {
            "date": "2026-12-16",
            "base": "EUR",
            "quote": "USD",
            "rate": 1.17,
        },
        {
            "date": "2026-12-16",
            "base": "EUR",
            "quote": "GBP",
            "rate": 0.86,
        },
        {
            "date": "2026-12-16",
            "base": "EUR",
            "quote": "JPY",
            "rate": 180.5,
        },
    ]
    
    mock_get.return_value.json.return_value = rows
    
    result = fetch_rates(
        date(2026, 12, 16),
        date(2026, 12, 16),
    )
    
    assert len(result) == 3
    
    assert all(
        row["date"] == "2026-12-16"
        for row in result
    )
    
def test_fetch_rates_date_boundaries(mock_get):
    start_date = date(2026, 12, 15)
    end_date = date(2026, 12, 17)
    
    rows = [
        {
            "date": day,
            "base": "EUR",
            "quote": quote,
            "rate": 1.5,
        }
        for day in [
            "2026-12-14",
            "2026-12-15",
            "2026-12-17",
            "2026-12-18",
        ]
        for quote in ["USD", "GBP", "JPY"]
    ]
    
    mock_get.return_value.json.return_value = rows
    result = fetch_rates(start_date, end_date)
    assert len(result) == 6
    
    assert {row["date"] for row in result} == {
        "2026-12-15",
        "2026-12-17",
    }
    
def test_fetch_rates_invalid_base(mock_get):
    # Arrange
    mock_get.return_value.json.return_value = [
        {
            "date": "2026-12-16",
            "base": "USD",
            "quote": "USD",
            "rate": 1.17
        }
    ]
    
    # Act - Assert
    with pytest.raises(
        ValueError,
        match="Đồng tiền cơ sở không đúng",
    ):
        fetch_rates()
        
def test_fetch_rates_invalid_quote(mock_get):
    mock_get.return_value.json.return_value = [
        {
            "date": "2026-12-16",
            "base": "EUR",
            "quote": "AUD",
            "rate": 1.17,
        }
    ]
    
    with pytest.raises(
        ValueError,
        match="Đồng tiền báo giá ngoài danh sách",
    ):
        fetch_rates()