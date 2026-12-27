from unittest.mock import Mock

import pytest
import requests
import fetch_rates as rates

@pytest.fixture
def retry_mocks(monkeypatch):
    mock_get = Mock()
    mock_sleep = Mock()
    
    monkeypatch.setattr(
        rates.requests,
        "get",
        mock_get,
    )
    
    monkeypatch.setattr(
        rates.time,
        "sleep",
        mock_sleep,
    )
    
    return mock_get, mock_sleep

def test_retry_succeeds_after_timeout(retry_mocks):
    mock_get, mock_sleep = retry_mocks
    
    response = requests.Response()
    response.status_code = 200
    
    mock_get.side_effect = [
        requests.exceptions.Timeout("Timeout lần 1"),
        response,
    ]
    
    result = rates.get_with_retry(
        rates.API_URL,
        params={"base": "EUR"},
    )
    
    assert result is response
    assert mock_get.call_count == 2
    
    mock_sleep.assert_called_once_with(2)
    
def test_retry_stops_after_max_attempts(retry_mocks):
    mock_get, mock_sleep = retry_mocks
    
    mock_get.side_effect = requests.exceptions.Timeout(
        "API timeout"
    )
    
    with pytest.raises(requests.exceptions.Timeout):
        rates.get_with_retry(
            rates.API_URL,
            params={"base": "EUR"},
        )
        
    assert mock_get.call_count == 3
    assert mock_sleep.call_count == 2
    assert mock_sleep.call_args_list[0].args == (2,)
    assert mock_sleep.call_args_list[1].args == (4,)
    
def test_http_400_is_not_retried(retry_mocks):
    mock_get, mock_sleep = retry_mocks
    
    response = requests.Response()
    response.status_code = 400
    response.url = rates.API_URL
    
    mock_get.return_value = response
    
    with pytest.raises(requests.exceptions.HTTPError):
        rates.get_with_retry(
            rates.API_URL,
            params={"base": "INVALID"},
        )
        
    assert mock_get.call_count == 1
    
    mock_sleep.assert_not_called()
    
def test_http_503_then_success(retry_mocks):
    mock_get, mock_sleep = retry_mocks
    
    failed = requests.Response()
    failed.status_code = 503
    failed.url = rates.API_URL
    
    success = requests.Response()
    success.status_code = 200
    success.url = rates.API_URL
    
    mock_get.side_effect = [
        failed,
        success,
    ]
    
    result = rates.get_with_retry(
        rates.API_URL,
        params={"base": "EUR"},
    )
    
    assert result is success
    assert mock_get.call_count == 2
    
    mock_sleep.assert_called_once_with(2)
    
def test_retry_respects_retry_after(retry_mocks):
    mock_get, mock_sleep = retry_mocks
    
    limited = requests.Response()
    limited.status_code = 429
    limited.url = rates.API_URL
    limited.headers["Retry-After"] = "10"
    
    success = requests.Response()
    success.status_code = 200
    success.url = rates.API_URL
    
    mock_get.side_effect = [
        limited,
        success,
    ]
    
    result = rates.get_with_retry(
        rates.API_URL,
        params={"base": "EUR"},
    )
    
    assert result is success
    assert mock_get.call_count == 2
    
    mock_sleep.assert_called_once_with(10)