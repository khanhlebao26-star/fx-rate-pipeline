from datetime import date
from unittest.mock import Mock

import fetch_rates
from observability import PipelineMetrics

def test_fetch_rates_counts_rows(monkeypatch):
    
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
    
    response = Mock()
    response.json.return_value = rows
    
    monkeypatch.setattr(
        fetch_rates,
        "get_with_retry",
        Mock(return_value=response),
    )
    
    metrics = PipelineMetrics()
    
    result = fetch_rates.fetch_rates(
        date(2026, 12, 16),
        date(2026, 12, 16),
        metrics=metrics,
    )
    
    assert len(result) == 3
    assert metrics.records_received == 4
    assert metrics.records_validated  == 3
    assert metrics.records_loaded  == 0
    