from decimal import Decimal
from unittest.mock import MagicMock
import load_rates

def test_load_rates_empty(monkeypatch):
    mock_fetch = MagicMock(return_value=[])
    mock_connection = MagicMock()
    
    monkeypatch.setattr(
        load_rates,
        "fetch_rates",
        mock_fetch,
    )
    
    monkeypatch.setattr(
        load_rates,
        "get_connection",
        mock_connection,
    )
    
    monkeypatch.setattr(
        "sys.argv",
        ["load_rates.py"],
    )
    
    load_rates.main()
    
    mock_fetch.assert_called_once_with(None, None)
    mock_connection.assert_not_called()
    
def test_load_rates_writes_records(monkeypatch):
    rows = [
        {
            "date": "2026-12-16",
            "base": "EUR",
            "quote": "USD",
            "rate": 1.17,
        }
    ]
    
    mock_fetch = MagicMock(return_value=rows)
    
    connection = MagicMock()
    cursor = (
        connection.__enter__.return_value
        .cursor.return_value.__enter__.return_value
    )
    
    monkeypatch.setattr(
        load_rates,
        "fetch_rates",
        mock_fetch,
    )
    
    monkeypatch.setattr(
        load_rates,
        "get_connection",
        lambda: connection,
    )
    
    monkeypatch.setattr(
        "sys.argv",
        ["load_rates.py"],
    )
    
    load_rates.main()
    
    cursor.executemany.assert_called_once()
    
    sql, records = cursor.executemany.call_args.args
    
    assert "ON CONFLICT" in sql
    assert len(records) == 1
    assert records[0][0] == "2026-12-16"
    assert records[0][1] == "EUR"
    assert records[0][2] == "USD"
    assert records[0][3] == Decimal("1.17")
    assert records[0][5] == "Frankfurter (ECB)"
    