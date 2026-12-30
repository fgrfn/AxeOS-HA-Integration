"""Number platform for AxeOS HA Integration."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from math import gcd, isfinite

from homeassistant.components.number import (
    NumberEntity,
    NumberEntityDescription,
    NumberMode,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import AxeOSApiError
from .const import DOMAIN
from .models import AxeOSConfigEntry

_LOGGER = logging.getLogger(__name__)

@dataclass(frozen=True, kw_only=True)
class AxeOSNumberEntityDescription(NumberEntityDescription):
    """Describe an AxeOS number entity."""

    data_path: str


NUMBER_TYPES: tuple[AxeOSNumberEntityDescription, ...] = (
    AxeOSNumberEntityDescription(
        key="fanspeed", translation_key="fanspeed", native_unit_of_measurement="%",
        native_min_value=0, native_max_value=100, native_step=1,
        mode=NumberMode.SLIDER, icon="mdi:fan", data_path="fanspeed",
    ),
    AxeOSNumberEntityDescription(
        key="frequency", translation_key="frequency", native_unit_of_measurement="MHz",
        native_min_value=200, native_max_value=600, native_step=5,
        mode=NumberMode.BOX, icon="mdi:sine-wave", data_path="frequency",
    ),
    AxeOSNumberEntityDescription(
        key="coreVoltage", translation_key="corevoltage", native_unit_of_measurement="mV",
        native_min_value=1000, native_max_value=1400, native_step=10,
        mode=NumberMode.BOX, icon="mdi:lightning-bolt", data_path="coreVoltage",
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AxeOSConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up AxeOS number entities."""
    coordinator = entry.runtime_data.coordinator
    api = entry.runtime_data.api

    entities = []
    for description in NUMBER_TYPES:
        entities.append(
            AxeOSNumberEntity(
                coordinator,
                api,
                entry.entry_id,
                description,
            )
        )

    async_add_entities(entities)


class AxeOSNumberEntity(CoordinatorEntity, NumberEntity):
    """Representation of an AxeOS Number entity."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator,
        api,
        entry_id: str,
        description: AxeOSNumberEntityDescription,
    ) -> None:
        """Initialize the number entity."""
        super().__init__(coordinator)
        self.entity_description = description
        self._api = api
        self._key = description.key
        self._data_path = description.data_path
        self._attr_unique_id = f"{entry_id}_{description.key}"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry_id)},
        }

    @property
    def native_value(self) -> float | None:
        """Return the current value."""
        if self.coordinator.data is None:
            return None
        data = self.coordinator.data
        value = data.get("manualFanSpeed", data.get("fanspeed")) if self._key == "fanspeed" else data.get(self._data_path)
        return value if isinstance(value, (int, float)) and not isinstance(value, bool) and isfinite(value) else None

    def _options(self) -> tuple[int, ...]:
        options = self._api.asic_options
        return options.get(self._key, ()) if isinstance(options, dict) else ()

    @property
    def native_min_value(self) -> float:
        options = self._options()
        return options[0] if options else self.entity_description.native_min_value

    @property
    def native_max_value(self) -> float:
        options = self._options()
        return options[-1] if options else self.entity_description.native_max_value

    @property
    def native_step(self) -> float:
        options = self._options()
        return gcd(*(b - a for a, b in zip(options, options[1:]))) if len(options) > 1 else self.entity_description.native_step

    @property
    def available(self) -> bool:
        """Return True if entity is available."""
        return (
            self.coordinator.last_update_success and self.native_value is not None
        )

    async def async_set_native_value(self, value: float) -> None:
        """Set new value."""
        if not isfinite(value) or int(value) != value:
            raise HomeAssistantError("AxeOS settings require whole numbers")
        try:
            if self._key == "fanspeed":
                success = await self._api.set_fanspeed(int(value))
            elif self._key == "frequency":
                success = await self._api.set_frequency(int(value))
            elif self._key == "coreVoltage":
                success = await self._api.set_voltage(int(value))
            else:
                raise HomeAssistantError(f"Unsupported AxeOS setting: {self._key}")
        except AxeOSApiError as err:
            raise HomeAssistantError(str(err)) from err

        if not success:
            raise HomeAssistantError(f"Failed to set {self._key} to {value}")

        await self.coordinator.async_request_refresh()
