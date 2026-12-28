from unittest.mock import Mock
import run_daily as daily

def test_run_daily_success(monkeypatch):
    mock_start = Mock()
    mock_finish = Mock()
    mock_incremental = Mock()
    mock_reconciliation = Mock()
    
    monkeypatch.setattr(
        daily,
        "start_run",
        mock_start,
    )
    
    monkeypatch.setattr(
        daily,
        "finish_run",
        mock_finish,
    )
    
    monkeypatch.setattr(
        daily,
        "run_incremental",
        mock_incremental,
    )
    
    monkeypatch.setattr(
        daily,
        "run_reconciliation",
        mock_reconciliation,
    )
    
    result = daily.run_daily()
    
    assert result == 0
    
    mock_start.assert_called_once()
    mock_incremental.assert_called_once()
    mock_reconciliation.assert_called_once()
    mock_finish.assert_called_once()
    
    args = mock_finish.call_args.args
    
    assert args[1] == "SUCCESS"
    
def test_run_daily_failure(monkeypatch):
    mock_start = Mock()
    mock_finish = Mock()
    mock_incremental = Mock(
        side_effect=RuntimeError(
            "API unavailable"
        )
    )
    
    mock_reconciliation = Mock()
    
    monkeypatch.setattr(
        daily,
        "start_run",
        mock_start,
    )
    
    monkeypatch.setattr(
        daily,
        "finish_run",
        mock_finish,
    )
    
    monkeypatch.setattr(
        daily,
        "run_incremental",
        mock_incremental,
    )
    
    monkeypatch.setattr(
        daily,
        "run_reconciliation",
        mock_reconciliation,
    )
    
    result = daily.run_daily()
    
    assert result == 1
    
    mock_reconciliation.assert_not_called()

    mock_finish.assert_called_once()

    args = mock_finish.call_args.args

    assert args[1] == "FAILED"

    assert "API unavailable" in args[4]
    
def test_run_daily_collects_metrics(monkeypatch):
    
    def fake_incremental(*, metrics):
        metrics.records_received += 9
        metrics.records_validated  += 9
        metrics.records_loaded  += 9
        
        return 9
    
    def fake_reconciliation(*, metrics):
        metrics.records_received += 6
        metrics.records_validated += 6
        metrics.records_loaded += 6
        
        return 6

    mock_finish = Mock()
    
    monkeypatch.setattr(
        daily, 
        "start_run",
        Mock(),
    )
    
    monkeypatch.setattr(
        daily, 
        "finish_run",
        mock_finish,
    )
    
    monkeypatch.setattr(
        daily, 
        "run_incremental",
        fake_incremental,
    )
    
    monkeypatch.setattr(
        daily, 
        "run_reconciliation",
        fake_reconciliation,
    )
    
    result = daily.run_daily()
    
    assert result == 0
    
    metrics = (
        mock_finish.call_args.args[2]
    )
    
    assert metrics.records_received == 15
    assert metrics.records_validated  == 15
    assert metrics.records_loaded  == 15
    