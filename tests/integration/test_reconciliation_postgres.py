from datetime import date
from unittest.mock import Mock

import pytest
import load_rates
import reconciliation

pytestmark = pytest.mark.integration

def test_reconciliation_backfills_missing_date(
    db_connect,
    monkeypatch
):
    def make_rates(day):
        return [
            {
                "date": day.isoformat(),
                "base": "EUR",
                "quote": quote,
                "rate": rate,
            }
            for quote, rate in [
                ("USD", 1.17),
                ("GBP", 0.86),
                ("JPY", 180.5),
            ]
        ]
        
    monkeypatch.setattr(
        load_rates,
        "get_connection",
        db_connect,
    )
    
    monkeypatch.setattr(
        reconciliation,
        "get_connection",
        db_connect,
    )
    
    for day in [
        date(2026, 12, 22),
        date(2026, 12, 23),
        date(2026, 12, 24),
    ]:
        load_rates.upsert_rates(make_rates(day))
        
    mock_fetch = Mock(
        return_value=make_rates(date(2026, 12, 21))
    )
    
    monkeypatch.setattr(
        reconciliation,
        "fetch_rates",
        mock_fetch,
    )
    
    loaded = reconciliation.run_reconciliation(
        end_date=date(2026, 12, 24),
        window_days=4,
    )
    
    assert loaded == 3
    
    mock_fetch.assert_called_once_with(
        date(2026, 12, 21),
        date(2026, 12, 21),
    )
    
    with db_connect() as conn:
        count = conn.execute(
            "SELECT COUNT(*) FROM fx_rates"
        ).fetchone()[0]
    
    assert count == 12
    
    loaded_again = reconciliation.run_reconciliation(
        end_date=date(2026, 12, 24),
        window_days=4,
    )
    
    assert loaded_again == 0
    assert mock_fetch.call_count == 1