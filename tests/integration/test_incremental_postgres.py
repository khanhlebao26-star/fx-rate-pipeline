from datetime import date
from decimal import Decimal

import pytest

import incremental
import load_rates

pytestmark = pytest.mark.integration

def test_incremental_backfills_missing_dates(
    db_connect,
    monkeypatch,
):
    def make_rates(day):
        return [
            {
                "date": day,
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
        incremental,
        "get_connection",
        db_connect,
    )
    
    load_rates.upsert_rates(
        make_rates("2026-12-15")
    )
    
    def fake_fetch(start_date, end_date):
        result = []
        
        for day in [
            date(2026, 12, 15),
            date(2026, 12, 16),
            date(2026, 12, 17),
        ]:
            if start_date <= day <= end_date:
                result.extend(
                    make_rates(day.isoformat())
                )
        
        return result
    
    monkeypatch.setattr(
        incremental,
        "fetch_rates",
        fake_fetch,
    )
    
    incremental.run_incremental(
        end_date=date(2026, 12, 17)
    )
    
    with db_connect() as conn:
        rows = conn.execute(
            """
            SELECT rate_date, COUNT(*)
            FROM fx_rates
            GROUP BY rate_date
            ORDER BY rate_date
            """
        ).fetchall()
        
    assert rows == [
        (date(2026, 12, 15), 3),
        (date(2026, 12, 16), 3),
        (date(2026, 12, 17), 3),
    ]
    
    incremental.run_incremental(
        end_date=date(2026, 12, 17)
    )
    
    with db_connect() as conn:
        count = conn.execute(
            "SELECT COUNT(*) FROM fx_rates"
        ).fetchone()[0]
        
    assert count == 9