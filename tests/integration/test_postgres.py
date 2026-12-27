import pytest
from decimal import Decimal
import load_rates


pytestmark = pytest.mark.integration

def test_postgres_connection(db_connect):
    with db_connect() as conn:
        result = conn.execute(
            "SELECT current_database()"
        ).fetchone()
        
    assert result[0] == "fx_rates_test"
    
    
@pytest.fixture
def sample_rates():
    return [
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
    
def test_loader_inserts_three_rates(
    db_connect,
    sample_rates,
    monkeypatch,
):
    monkeypatch.setattr(
        load_rates,
        "fetch_rates",
        lambda start, end: sample_rates,
    )
    
    monkeypatch.setattr(
        load_rates,
        "get_connection",
        db_connect,
    )
    
    monkeypatch.setattr(
        "sys.argv",
        ["load_rates.py"],
    )
    
    load_rates.main()
    
    with db_connect() as conn:
        count = conn.execute(
            "SELECT COUNT(*) FROM fx_rates"
        ).fetchone()[0]
        
    assert count == 3
    
def test_loader_upsearts_without_duplicates(
    db_connect,
    sample_rates,
    monkeypatch,
):
    monkeypatch.setattr(
        load_rates,
        "fetch_rates",
        lambda start, end: sample_rates,
    )
    
    monkeypatch.setattr(
        load_rates,
        "get_connection",
        db_connect,
    )

    monkeypatch.setattr(
        "sys.argv",
        ["load_rates.py"],
    )
    
    load_rates.main()
    load_rates.main()
    
    with db_connect() as conn:
        count = conn.execute(
            "SELECT COUNT(*) FROM fx_rates"
        ).fetchone()[0]
        
    assert count == 3
    
def test_loader_updates_existing_rate(
    db_connect,
    sample_rates,
    monkeypatch,
):
    monkeypatch.setattr(
        load_rates,
        "fetch_rates",
        lambda start, end: sample_rates,
    )
    
    monkeypatch.setattr(
        load_rates,
        "get_connection",
        db_connect,
    )
    
    monkeypatch.setattr(
        "sys.argv",
       ["load_rates.py"],
    )
    
    load_rates.main()
    
    sample_rates[0]["rate"] = 1.18
    
    load_rates.main()
    
    with db_connect() as conn:
        count = conn.execute(
            "SELECT COUNT(*) FROM fx_rates"
        ).fetchone()[0]
        
        usd_rate = conn.execute(
            """
            SELECT rate
            FROM fx_rates
            WHERE rate_date = %s
                AND base_currency = %s
                AND quote_currency = %s
            """,
            ("2026-12-16", "EUR", "USD")
        ).fetchone()[0]
        
    assert count == 3
    assert usd_rate == Decimal("1.18")