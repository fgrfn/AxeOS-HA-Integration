"""Tests for the AxeOS HA Integration API."""
from unittest.mock import AsyncMock, MagicMock

import aiohttp
import pytest
from aiohttp import ClientSession

from custom_components.axeos_ha_integration.api import AxeOSAPI, AxeOSApiError


@pytest.fixture
def mock_session():
    """Create a mock aiohttp ClientSession."""
    return MagicMock(spec=ClientSession)


@pytest.fixture
def api(mock_session):
    """Create an AxeOSAPI instance with mock session."""
    return AxeOSAPI(mock_session, "192.168.1.100")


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
        "GET", "http://192.168.1.100/api/system/info", json=None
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
        "POST", "http://192.168.1.100/api/system/restart", json=None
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
    """Test setting frequency successfully."""
    prepare_response(mock_session)

    result = await api.set_frequency(500)

    assert result is True
    mock_session.request.assert_called_once_with(
        "POST",
        "http://192.168.1.100/api/system/frequency",
        json={"frequency": 500},
    )


@pytest.mark.asyncio
async def test_set_voltage_success(api, mock_session):
    """Test setting voltage successfully."""
    prepare_response(mock_session)

    result = await api.set_voltage(1200)

    assert result is True
    mock_session.request.assert_called_once_with(
        "POST",
        "http://192.168.1.100/api/system/voltage",
        json={"voltage": 1200},
    )


@pytest.mark.asyncio
async def test_set_fanspeed_success(api, mock_session):
    """Test setting fan speed successfully."""
    prepare_response(mock_session)

    result = await api.set_fanspeed(75)

    assert result is True
    mock_session.request.assert_called_once_with(
        "POST",
        "http://192.168.1.100/api/system/fanspeed",
        json={"fanspeed": 75},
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

    with pytest.raises(AxeOSApiError, match="offline"):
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
        "POST", f"http://192.168.1.100{path}", json=None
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
