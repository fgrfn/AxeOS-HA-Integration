"""Tests for AxeOS switch entities."""

from unittest.mock import AsyncMock, MagicMock

import pytest
from homeassistant.exceptions import HomeAssistantError

from custom_components.axeos_ha_integration.api import AxeOSApiError
from custom_components.axeos_ha_integration.models import AxeOSRuntimeData
from custom_components.axeos_ha_integration.switch import async_setup_entry


@pytest.mark.asyncio
async def test_switch_setup_states_and_commands():
    """Set up switches, decode states, and send commands."""
    coordinator = MagicMock()
    coordinator.data = {
        "autofanspeed": "on",
        "invertfanpolarity": 0,
        "flipscreen": True,
        "invertscreen": "false",
        "autoscreenoff": 1,
    }
    coordinator.last_update_success = True
    coordinator.async_request_refresh = AsyncMock()
    api = MagicMock()
    api.set_setting = AsyncMock(return_value=True)
    hass = MagicMock()
    entry = MagicMock(entry_id="entry-id")
    entry.data = {"host": "192.0.2.1"}
    entry.runtime_data = AxeOSRuntimeData(
        coordinator=coordinator, api=api, host="192.0.2.1", name="Miner"
    )
    async_add_entities = MagicMock()

    await async_setup_entry(hass, entry, async_add_entities)

    entities = async_add_entities.call_args.args[0]
    by_key = {entity._key: entity for entity in entities}
    assert by_key["autofanspeed"].is_on is True
    assert by_key["invertfanpolarity"].is_on is False
    assert by_key["autofanspeed"].available is True

    await by_key["autofanspeed"].async_turn_off()
    await by_key["autofanspeed"].async_turn_on()

    assert api.set_setting.await_args_list[0].args == ("autofanspeed", False)
    assert api.set_setting.await_args_list[1].args == ("autofanspeed", True)
    assert coordinator.async_request_refresh.await_count == 2


def make_entry(coordinator_data):
    coordinator = MagicMock()
    coordinator.data = coordinator_data
    coordinator.last_update_success = True
    coordinator.async_request_refresh = AsyncMock()
    api = MagicMock()
    api.set_setting = AsyncMock(return_value=True)
    api.pause_mining = AsyncMock(return_value=True)
    api.resume_mining = AsyncMock(return_value=True)
    entry = MagicMock(entry_id="entry-id")
    entry.data = {"host": "192.0.2.1"}
    entry.runtime_data = AxeOSRuntimeData(
        coordinator=coordinator, api=api, host="192.0.2.1", name="Miner"
    )
    return coordinator, api, entry


@pytest.mark.asyncio
async def test_mining_switch_unavailable_when_field_missing():
    """Mining switch is always registered but unavailable without miningPaused."""
    coordinator, _, entry = make_entry({"autofanspeed": 1})
    async_add_entities = MagicMock()
    await async_setup_entry(MagicMock(), entry, async_add_entities)
    mining = next(
        entity
        for entity in async_add_entities.call_args.args[0]
        if entity._key == "mining"
    )
    assert mining.is_on is None
    assert mining.available is False

    coordinator.data = {"miningPaused": False}
    assert mining.is_on is True
    assert mining.available is True

    coordinator.last_update_success = False
    assert mining.available is False


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("value", "expected_on"),
    [
        (False, True),
        (0, True),
        ("false", True),
        (True, False),
        (1, False),
        ("true", False),
        (" YES ", False),
        ("off", True),
        ("", None),
        ("unknown", None),
        (2, None),
        (-1, None),
        (0.5, None),
        (None, None),
    ],
)
async def test_mining_switch_state_decoding(value, expected_on):
    """Mining switch state is the inverse of miningPaused."""
    _, _, entry = make_entry({"miningPaused": value})
    async_add_entities = MagicMock()
    await async_setup_entry(MagicMock(), entry, async_add_entities)
    mining = next(
        entity
        for entity in async_add_entities.call_args.args[0]
        if entity._key == "mining"
    )
    assert mining.is_on is expected_on
    assert mining.available is (expected_on is not None)


@pytest.mark.asyncio
async def test_mining_switch_commands_pause_resume_and_refresh():
    """Turning the switch off pauses, on resumes, and both refresh."""
    coordinator, api, entry = make_entry({"miningPaused": False})
    async_add_entities = MagicMock()
    await async_setup_entry(MagicMock(), entry, async_add_entities)
    mining = next(
        entity
        for entity in async_add_entities.call_args.args[0]
        if entity._key == "mining"
    )

    await mining.async_turn_off()
    await mining.async_turn_on()

    api.pause_mining.assert_awaited_once_with()
    api.resume_mining.assert_awaited_once_with()
    assert coordinator.async_request_refresh.await_count == 2


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("method", "api_method", "message"),
    [
        ("async_turn_off", "pause_mining", "Failed to pause mining"),
        ("async_turn_on", "resume_mining", "Failed to resume mining"),
    ],
)
async def test_mining_switch_reports_command_failure(method, api_method, message):
    """Failed pause/resume is visible to Home Assistant without refresh."""
    coordinator, api, entry = make_entry({"miningPaused": False})
    getattr(api, api_method).return_value = False
    async_add_entities = MagicMock()
    await async_setup_entry(MagicMock(), entry, async_add_entities)
    mining = next(
        entity
        for entity in async_add_entities.call_args.args[0]
        if entity._key == "mining"
    )

    with pytest.raises(HomeAssistantError, match=message):
        await getattr(mining, method)()

    coordinator.async_request_refresh.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("method", "api_method", "message"),
    [
        ("async_turn_off", "pause_mining", "Failed to pause mining"),
        ("async_turn_on", "resume_mining", "Failed to resume mining"),
    ],
)
async def test_mining_switch_wraps_api_error(method, api_method, message):
    """HTTP/network errors become HomeAssistantError without refresh."""
    coordinator, api, entry = make_entry({"miningPaused": False})
    getattr(api, api_method).side_effect = AxeOSApiError("offline")
    async_add_entities = MagicMock()
    await async_setup_entry(MagicMock(), entry, async_add_entities)
    mining = next(
        entity
        for entity in async_add_entities.call_args.args[0]
        if entity._key == "mining"
    )

    with pytest.raises(HomeAssistantError, match=message):
        await getattr(mining, method)()

    coordinator.async_request_refresh.assert_not_awaited()
