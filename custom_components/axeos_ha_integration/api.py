import asyncio
import logging
from collections.abc import Callable
from typing import Any, cast
from urllib.parse import urlsplit

import aiohttp

from .const import (
    API_SYSTEM,
    API_SYSTEM_ASIC,
    API_SYSTEM_FANSPEED,
    API_SYSTEM_FREQUENCY,
    API_SYSTEM_INFO,
    API_SYSTEM_PAUSE,
    API_SYSTEM_RESTART,
    API_SYSTEM_RESUME,
    API_SYSTEM_VOLTAGE,
)

_LOGGER = logging.getLogger(__name__)

API_TIMEOUT = 10


def _normalize_host(host: str) -> str:
    """Return a bare HTTP host and reject URLs the client cannot represent."""
    value = host.strip()
    candidate = value if "://" in value else f"http://{value}"
    parsed = urlsplit(candidate)
    if (
        parsed.scheme.lower() != "http"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.path not in ("", "/")
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("Host must be a hostname or an HTTP URL without a path")
    try:
        port = parsed.port
    except ValueError as err:
        raise ValueError("Host contains an invalid port") from err
    normalized = f"[{parsed.hostname}]" if ":" in parsed.hostname else parsed.hostname
    return f"{normalized}:{port}" if port is not None else normalized


class AxeOSApiError(Exception):
    """Raised when communication with an AxeOS miner fails."""

    def __init__(self, message: str, *, status: int | None = None):
        super().__init__(message)
        self.status = status


class AxeOSAuthError(AxeOSApiError):
    """The miner rejected API authentication."""


# Older firmware/forks may not expose /api/system/asic.
LEGACY_LIMITS = {"frequency": (200, 600), "coreVoltage": (1000, 1400)}


def _parse_options(value: Any) -> tuple[int, ...] | None:
    """Accept only a nonempty array of positive integer model options."""
    if value is None or value == []:
        return None
    if not isinstance(value, list) or not all(type(item) is int and item > 0 for item in value):
        raise AxeOSApiError("Miner returned invalid ASIC setting options")
    return tuple(sorted(set(value)))


class AxeOSAPI:
    """Client class to communicate with an AxeOS miner via HTTP."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        host: str,
        password: str | None = None,
        *,
        on_auth_error: Callable[[], None] | None = None,
    ):
        self.session = session
        self.host = _normalize_host(host)
        self._auth = aiohttp.BasicAuth("", password, encoding="utf-8") if password else None
        self._on_auth_error = on_auth_error
        self.system_info = {}
        self.asic_options: dict[str, tuple[int, ...]] = {}

    async def _request(
        self,
        method: str,
        path: str,
        *,
        json_body: dict[str, Any] | None = None,
        expect_json: bool = False,
    ) -> dict[str, Any] | bool:
        """Send a request and ensure the response is always released."""
        url = f"http://{self.host}{path}"
        try:
            async with asyncio.timeout(API_TIMEOUT):
                async with self.session.request(
                    method, url, json=json_body, auth=self._auth, allow_redirects=False
                ) as response:
                    if response.status == 401:
                        if self._on_auth_error is not None:
                            self._on_auth_error()
                        raise AxeOSAuthError("Miner returned HTTP 401 (authentication required)", status=401)
                    if not 200 <= response.status < 300:
                        raise AxeOSApiError(
                            f"AxeOS request to {url} returned HTTP {response.status}",
                            status=response.status,
                        )

                    if not expect_json:
                        return True

                    payload = await response.json()
                    if not isinstance(payload, dict):
                        raise AxeOSApiError(
                            f"AxeOS request to {url} returned an invalid response"
                        )
                    return cast(dict[str, Any], payload)
        except TimeoutError as err:
            raise AxeOSApiError(f"AxeOS request to {url} timed out") from err
        except aiohttp.ClientError:
            raise AxeOSApiError(f"AxeOS request to {url} failed") from None
        except ValueError as err:
            raise AxeOSApiError(
                f"AxeOS request to {url} returned invalid JSON"
            ) from err

    async def get_system_info(self) -> dict[str, Any]:
        """Fetches system info (GET /api/system/info)."""
        self.system_info = cast(
            dict[str, Any],
            await self._request("GET", API_SYSTEM_INFO, expect_json=True),
        )
        return self.system_info

    async def restart_system(self) -> bool:
        """Restarts the miner (POST /api/system/restart)."""
        await self._request("POST", API_SYSTEM_RESTART)
        _LOGGER.info("Restart command sent successfully to %s", self.host)
        return True

    async def refresh_asic_options(self) -> None:
        """Read firmware-specific safe clock and voltage options."""
        try:
            payload = cast(dict[str, Any], await self._request(
                "GET", API_SYSTEM_ASIC, expect_json=True
            ))
        except AxeOSApiError as err:
            if err.status not in (404, 405):
                raise
            self.asic_options = {}
            return
        options = {}
        for key, field in (("frequency", "frequencyOptions"), ("coreVoltage", "voltageOptions")):
            values = _parse_options(payload.get(field))
            if values is not None:
                options[key] = values
        self.asic_options = options

    async def _validate_asic_setting(self, key: str, value: int) -> None:
        await self.refresh_asic_options()
        options = self.asic_options.get(key)
        minimum, maximum = LEGACY_LIMITS[key]
        if type(value) is not int or (
            value not in options if options else not minimum <= value <= maximum
        ):
            raise AxeOSApiError(f"Unsupported {key} value: {value}")

    async def _set_control(self, key: str, value: int, path: str, legacy_key: str) -> bool:
        try:
            await self._request("PATCH", API_SYSTEM, json_body={key: value})
        except AxeOSApiError as err:
            if err.status not in (404, 405):
                raise
            await self._request("POST", path, json_body={legacy_key: value})
        return True

    async def set_frequency(self, frequency: int) -> bool:
        """Set the mining frequency."""
        await self._validate_asic_setting("frequency", frequency)
        return await self._set_control("frequency", frequency, API_SYSTEM_FREQUENCY, "frequency")

    async def set_voltage(self, voltage: int) -> bool:
        """Set the core voltage."""
        await self._validate_asic_setting("coreVoltage", voltage)
        return await self._set_control("coreVoltage", voltage, API_SYSTEM_VOLTAGE, "voltage")

    async def set_fanspeed(self, fanspeed: int) -> bool:
        """Set the manual fan target without changing automatic fan control."""
        if type(fanspeed) is not int or not 0 <= fanspeed <= 100:
            raise AxeOSApiError("Fan speed must be an integer from 0 to 100")
        if not self.system_info:
            await self.get_system_info()
        # ESP-Miner v2.9 exposed the writable target as fanspeed. Later
        # versions expose a separate manualFanSpeed setting in system info.
        key = "manualFanSpeed" if "manualFanSpeed" in self.system_info else "fanspeed"
        return await self._set_control(key, fanspeed, API_SYSTEM_FANSPEED, "fanspeed")

    async def pause_mining(self) -> bool:
        """Pause mining (POST /api/system/pause)."""
        await self._request("POST", API_SYSTEM_PAUSE)
        _LOGGER.info("Mining paused on %s", self.host)
        return True

    async def resume_mining(self) -> bool:
        """Resume mining (POST /api/system/resume)."""
        await self._request("POST", API_SYSTEM_RESUME)
        _LOGGER.info("Mining resumed on %s", self.host)
        return True

    async def set_setting(self, key: str, value: bool) -> bool:
        """Update a boolean setting via PATCH /api/system."""
        await self._request("PATCH", API_SYSTEM, json_body={key: value})
        _LOGGER.info("Setting %s=%s on %s", key, value, self.host)
        return True
