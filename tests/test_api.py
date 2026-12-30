"""Tests for the AxeOS HA Integration API."""
from unittest.mock import AsyncMock, MagicMock, call

import aiohttp
import pytest
from aiohttp import ClientSession

from custom_components.axeos_ha_integration.api import AxeOSAPI, AxeOSApiError, AxeOSAuthError


@pytest.fixture
def mock_session():
    """Create a mock aiohttp ClientSession."""
    return MagicMock(spec=ClientSession)


@pytest.fixture
def api(mock_session):
    """Create an AxeOSAPI instance with mock session."""
    api = AxeOSAPI(mock_session, "192.168.1.100")
    api.system_info = {"manualFanSpeed": 50}
    return api


def prepare_response(mock_session, status=200, payload=None):
    """Prepare an async response context manager."""
    response = MagicMock()
    response.status = status
    response.json = AsyncMock(return_value=payload)
    context = MagicMock()
    context.__aenter__ = AsyncMock(return_value=response)
    context.__aexit__ = AsyncMock(return_value=None)
    mock_session.request = MagicMock(return_value=context)
    return context, response


@pytest.mark.asyncio
async def test_get_system_info_success(api, mock_session):
    """Test successful system info retrieval."""
    context, _ = prepare_response(
        mock_session,
        payload={
            "power": 12.5,
            "voltage": 5000,
            "current": 2500,
            "temp": 45.5,
            "hashRate": 500.0,
        },
    )

    result = await api.get_system_info()

    assert result is not None
    assert result["power"] == 12.5
    assert result["temp"] == 45.5
    assert result["hashRate"] == 500.0
    mock_session.request.assert_called_once_with(
        "GET", "http://192.168.1.100/api/system/info", json=None, auth=None, allow_redirects=False
    )
    context.__aexit__.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_system_info_failure(api, mock_session):
    """Test system info retrieval failure."""
    prepare_response(mock_session, status=404)

    with pytest.raises(AxeOSApiError, match="HTTP 404"):
        await api.get_system_info()


@pytest.mark.asyncio
async def test_restart_system_success(api, mock_session):
    """Test successful system restart."""
    prepare_response(mock_session)

    result = await api.restart_system()

    assert result is True
    mock_session.request.assert_called_once_with(
        "POST", "http://192.168.1.100/api/system/restart", json=None, auth=None, allow_redirects=False
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("status", [201, 202, 204])
async def test_commands_accept_all_success_statuses(api, mock_session, status):
    """Successful commands may legitimately return any HTTP 2xx status."""
    prepare_response(mock_session, status=status)

    assert await api.restart_system() is True


@pytest.mark.asyncio
async def test_restart_system_failure(api, mock_session):
    """Test system restart failure."""
    prepare_response(mock_session, status=500)

    with pytest.raises(AxeOSApiError, match="HTTP 500"):
        await api.restart_system()


@pytest.mark.asyncio
async def test_set_frequency_success(api, mock_session):
    prepare_response(mock_session, payload={"frequencyOptions": [500], "voltageOptions": [1200]})
    assert await api.set_frequency(500) is True
    assert mock_session.request.call_args_list == [
        call("GET", "http://192.168.1.100/api/system/asic", json=None, auth=None, allow_redirects=False),
        call("PATCH", "http://192.168.1.100/api/system", json={"frequency": 500}, auth=None, allow_redirects=False),
    ]


@pytest.mark.asyncio
async def test_set_voltage_success(api, mock_session):
    prepare_response(mock_session, payload={"frequencyOptions": [500], "voltageOptions": [1200]})
    assert await api.set_voltage(1200) is True
    assert mock_session.request.call_args_list == [
        call("GET", "http://192.168.1.100/api/system/asic", json=None, auth=None, allow_redirects=False),
        call("PATCH", "http://192.168.1.100/api/system", json={"coreVoltage": 1200}, auth=None, allow_redirects=False),
    ]


@pytest.mark.asyncio
async def test_set_fanspeed_success(api, mock_session):
    """Test setting fan speed successfully."""
    prepare_response(mock_session)

    result = await api.set_fanspeed(75)

    assert result is True
    mock_session.request.assert_called_once_with(
        "PATCH",
        "http://192.168.1.100/api/system",
        json={"manualFanSpeed": 75}, auth=None, allow_redirects=False,
    )


@pytest.mark.asyncio
async def test_invalid_json_raises_api_error(api, mock_session):
    """Test invalid JSON is reported to the caller."""
    _, response = prepare_response(mock_session)
    response.json.side_effect = ValueError("invalid json")

    with pytest.raises(AxeOSApiError, match="invalid JSON"):
        await api.get_system_info()


@pytest.mark.asyncio
async def test_client_error_raises_api_error(api, mock_session):
    """Test connection errors are reported to the caller."""
    mock_session.request = MagicMock(side_effect=aiohttp.ClientError("offline"))

    with pytest.raises(AxeOSApiError, match="failed"):
        await api.get_system_info()


@pytest.mark.asyncio
async def test_host_with_protocol(mock_session):
    """Test that protocol is stripped from host."""
    api = AxeOSAPI(mock_session, "http://192.168.1.100")

    assert api.host == "192.168.1.100"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (" 192.168.1.100 ", "192.168.1.100"),
        ("http://miner.local/", "miner.local"),
        ("miner.local:8080", "miner.local:8080"),
        ("http://[fd00::42]:8080", "[fd00::42]:8080"),
    ],
)
def test_host_is_normalized(mock_session, value, expected):
    assert AxeOSAPI(mock_session, value).host == expected


@pytest.mark.parametrize(
    "value",
    ["https://miner.local", "http://miner.local/admin", "http://user@miner.local", "miner.local:bad"],
)
def test_unsupported_host_input_is_rejected(mock_session, value):
    with pytest.raises(ValueError):
        AxeOSAPI(mock_session, value)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("pause_mining", "/api/system/pause"),
        ("resume_mining", "/api/system/resume"),
    ],
)
async def test_pause_resume_mining_success(api, mock_session, method, path):
    """Pause and resume POST to their endpoints and return True."""
    prepare_response(mock_session)

    assert await getattr(api, method)() is True
    mock_session.request.assert_called_once_with(
        "POST", f"http://192.168.1.100{path}", json=None, auth=None, allow_redirects=False
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("pause_mining", "/api/system/pause"),
        ("resume_mining", "/api/system/resume"),
    ],
)
async def test_pause_resume_mining_failure(api, mock_session, method, path):
    """Pause and resume failures raise AxeOSApiError."""
    prepare_response(mock_session, status=500)

    with pytest.raises(AxeOSApiError, match="HTTP 500"):
        await getattr(api, method)()


@pytest.mark.asyncio
@pytest.mark.parametrize("status", [404, 405])
async def test_legacy_fan_fallback(api, mock_session, status):
    unsupported, _ = prepare_response(mock_session, status=status)
    ok, _ = prepare_response(mock_session)
    mock_session.request.side_effect = [unsupported, ok]
    assert await api.set_fanspeed(65)
    assert mock_session.request.call_args_list[-1] == call(
        "POST", "http://192.168.1.100/api/system/fanspeed",
        json={"fanspeed": 65}, auth=None, allow_redirects=False
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("status", [302, 401, 403, 429, 500])
async def test_command_error_never_retries(api, mock_session, status):
    prepare_response(mock_session, status=status)
    with pytest.raises(AxeOSApiError):
        await api.set_fanspeed(65)
    assert mock_session.request.call_count == 1


@pytest.mark.asyncio
async def test_authentication_callback_and_no_redirect(mock_session):
    callback = MagicMock()
    api = AxeOSAPI(mock_session, "miner.local", "example-password", on_auth_error=callback)
    api.system_info = {"manualFanSpeed": 50}
    prepare_response(mock_session, status=401)
    with pytest.raises(AxeOSAuthError) as error:
        await api.set_fanspeed(50)
    assert "example-password" not in str(error.value)
    callback.assert_called_once()
    mock_session.request.assert_called_once_with(
        "PATCH", "http://miner.local/api/system", json={"manualFanSpeed": 50},
        auth=aiohttp.BasicAuth("", "example-password", encoding="utf-8"), allow_redirects=False
    )


@pytest.mark.asyncio
async def test_model_options_validate_and_allow_newer_ranges(api, mock_session):
    prepare_response(mock_session, payload={"frequencyOptions": [700, 750]})
    with pytest.raises(AxeOSApiError, match="Unsupported"):
        await api.set_frequency(725)
    assert mock_session.request.call_count == 1
    assert await api.set_frequency(750)


@pytest.mark.asyncio
async def test_legacy_asic_limits(api, mock_session):
    unsupported, _ = prepare_response(mock_session, status=404)
    ok, _ = prepare_response(mock_session)
    mock_session.request.side_effect = [unsupported, ok]
    assert await api.set_frequency(500)
    prepare_response(mock_session, status=404)
    with pytest.raises(AxeOSApiError, match="Unsupported"):
        await api.set_frequency(750)
    assert mock_session.request.call_count == 1


@pytest.mark.asyncio
async def test_bad_asic_response_refuses_write(api, mock_session):
    prepare_response(mock_session, payload={"frequencyOptions": [500, "750"]})
    with pytest.raises(AxeOSApiError, match="invalid ASIC"):
        await api.set_frequency(500)
    assert mock_session.request.call_count == 1


@pytest.mark.asyncio
async def test_timeout_does_not_retry_command(api, mock_session):
    mock_session.request = MagicMock(side_effect=TimeoutError)
    with pytest.raises(AxeOSApiError, match="timed out"):
        await api.set_fanspeed(65)
    assert mock_session.request.call_count == 1


@pytest.mark.asyncio
async def test_asic_auth_failure_prevents_control_write(api, mock_session):
    prepare_response(mock_session, status=401)
    with pytest.raises(AxeOSAuthError):
        await api.set_frequency(500)
    assert mock_session.request.call_count == 1


@pytest.mark.asyncio
async def test_old_stock_firmware_fan_target(api, mock_session):
    api.system_info = {"fanspeed": 45, "version": "v2.9.0"}
    prepare_response(mock_session)
    assert await api.set_fanspeed(65)
    mock_session.request.assert_called_once_with(
        "PATCH", "http://192.168.1.100/api/system", json={"fanspeed": 65},
        auth=None, allow_redirects=False
    )
