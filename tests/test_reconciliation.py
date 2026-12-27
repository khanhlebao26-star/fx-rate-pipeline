from datetime import date
from unittest.mock import Mock
import pytest
import reconciliation

def test_expected_dates_exclude_holidays():
    result = reconciliation.expected_publication_dates(
        date(2026, 12, 24),
        date(2026, 12, 28),
    )
    
    assert result == {
        date(2026, 12, 24),
        date(2026, 12, 28),
    }
    
def test_find_missing_date():
    day = date(2026, 12, 21)
    
    existing_keys = {
        (day, "USD"),
        (day, "GBP"),
    }
    
    result = reconciliation.find_missing_dates(
        day,
        day,
        existing_keys,
    )
    
    assert result == [day]
    
def test_find_complete_date():
    day = date(2026, 12, 21)
    
    existing_keys = {
        (day, "USD"),
        (day, "GBP"),
        (day, "JPY"),
    }
    
    result = reconciliation.find_missing_dates(
        day,
        day,
        existing_keys,
    )
    
    assert result == []
    
def test_unknown_calendar_year():
    with pytest.raises(ValueError, match="Chưa có lịch TARGET"):
        reconciliation.expected_publication_dates(
            date(2028, 1, 3),
            date(2028, 1, 3)
        )
        
def test_empty_api_does_not_upsert(monkeypatch):
    monkeypatch.setattr(
        reconciliation,
        "get_existing_keys",
        Mock(return_value=set()),
    )
    
    monkeypatch.setattr(
        reconciliation,
        "fetch_rates",
        Mock(return_value=[]),
    )
    
    mock_upsert = Mock()
    
    monkeypatch.setattr(
        reconciliation,
        "upsert_rates",
        mock_upsert,
    )
    
    with pytest.raises(RuntimeError, match="API không trả"):
        reconciliation.run_reconciliation(
            end_date=date(2026, 12, 21),
            window_days=1,
        )
        
        mock_upsert.assert_not_called()