from datetime import date
import pytest
from incremental import plan_incremental_range
from unittest.mock import Mock
import incremental

def test_plan_incremental_range():
    latest = date(2026, 12, 18)
    end = date(2026, 12, 24)
    
    start_date, end_date = plan_incremental_range(
        latest,
        end,
        lookback_days=3,
    )
    
    assert start_date == date(2026, 12, 16)
    assert end_date == date(2026, 12, 24)
    
def test_plan_incremental_range_empty_database():
    start_date, end_date = plan_incremental_range(
        latest_date=None,
        end_date=date(2026, 12, 24),
        bootstrap_days=30,
    )
    
    assert start_date == date(2026, 11, 25)
    assert end_date == date(2026, 12, 24)
    
    assert (end_date - start_date).days + 1 == 30
    
def test_plan_incremental_range_after_downtime():
    start_date, end_date = plan_incremental_range(
        latest_date=date(2026, 12, 10),
        end_date=date(2026, 12, 24),
        lookback_days=3,
    )
    
    assert start_date == date(2026, 12, 8)
    assert end_date == date(2026, 12, 24)
    
def test_plan_incremental_range_latest_is_today():
    start_date, end_date = plan_incremental_range(
        latest_date=date(2026, 12, 24),
        end_date=date(2026, 12, 23)
    )
    
    assert start_date == date(2026, 12, 21)
    assert end_date == date(2026, 12, 23)
    
def test_plan_incremental_range_future_date():
    with pytest.raises(
        ValueError,
        match="nằm trong tương lai",
    ):
        plan_incremental_range(
            latest_date=date(2026, 12, 30),
            end_date=date(2026, 12, 23),
        )
        
@pytest.mark.parametrize("lookback_days", [0, -1])
def test_plan_incremental_range_invalid_lookback(
    lookback_days,
):
    with pytest.raises(
        ValueError,
        match="lookback_days",
    ):
        plan_incremental_range(
            latest_date=date(2026, 12, 18),
            end_date=date(2026, 12, 24),
            lookback_days=lookback_days,
        )
        
def test_run_incremental_uses_planned_range(monkeypatch):
    sample_rates = [
        {
            "date": "2026-12-18",
            "base": "EUR",
            "quote": "USD",
            "rate": 1.17,
        }
    ]
    
    mock_latest = Mock(
        return_value=date(2026, 12, 18)
    )
    
    mock_fetch = Mock(return_value=sample_rates)
    mock_upsert = Mock(return_value=1)
    
    monkeypatch.setattr(
        incremental,
        "get_latest_rate_date",
        mock_latest,
    )
    
    monkeypatch.setattr(
        incremental,
        "fetch_rates",
        mock_fetch,
    )
    
    monkeypatch.setattr(
        incremental,
        "upsert_rates",
        mock_upsert,
    )
    
    result = incremental.run_incremental(
        end_date=date(2026, 12, 24)
    )
    
    mock_fetch.assert_called_once_with(
        date(2026, 12, 16),
        date(2026, 12, 24),
    )
    
    mock_upsert.assert_called_once_with(sample_rates)
    
    assert result == 1
    
def test_incremental_does_not_load_when_fetch_fails(
    monkeypatch,
):
    monkeypatch.setattr(
        incremental,
        "get_latest_rate_date",
        Mock(return_value=date(2026, 12, 18)),
    )
    
    monkeypatch.setattr(
        incremental,
        "fetch_rates",
        Mock(side_effect=ValueError("Dữ liệu API sai")),
    )
    
    mock_upsert = Mock()
    
    monkeypatch.setattr(
        incremental,
        "upsert_rates",
        mock_upsert,
    )
    
    with pytest.raises(
        ValueError,
        match="Dữ liệu API sai",
    ):
        incremental.run_incremental(
            end_date=date(2026, 12, 24)
        )
        
    mock_upsert.assert_not_called()