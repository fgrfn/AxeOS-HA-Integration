"""Config Flow for AxeOS-HA-Integration."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant import config_entries, exceptions
from homeassistant.config_entries import ConfigFlowResult
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from homeassistant.helpers.selector import TextSelector, TextSelectorConfig, TextSelectorType

from .api import AxeOSAPI, AxeOSApiError, AxeOSAuthError
from .const import (
    CONF_HOST,
    CONF_NAME,
    CONF_PASSWORD,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MIN_SCAN_INTERVAL,
)

SCAN_INTERVAL_SCHEMA = vol.All(vol.Coerce(int), vol.Range(min=MIN_SCAN_INTERVAL))

PASSWORD_SELECTOR = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_HOST): str,
        vol.Optional(CONF_NAME): str,
        vol.Optional(CONF_PASSWORD): PASSWORD_SELECTOR,
        vol.Optional(
            "scan_interval", default=DEFAULT_SCAN_INTERVAL
        ): SCAN_INTERVAL_SCHEMA,
    }
)


class CannotConnect(exceptions.HomeAssistantError):
    """Error: Cannot connect to AxeOS miner."""


class AxeOSHaIntegrationConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for AxeOS-HA-Integration."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        """Get the options flow for this handler."""
        return AxeOSOptionsFlowHandler(config_entry)

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """First step: ask for host, optional name, and scan interval."""
        errors: dict[str, str] = {}

        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            requested_name = user_input.get(CONF_NAME, "").strip()
            scan_interval = user_input.get("scan_interval", DEFAULT_SCAN_INTERVAL)

            if not host:
                errors["host"] = "invalid_host"
            else:
                session = async_get_clientsession(self.hass)
                try:
                    api = AxeOSAPI(session, host, user_input.get(CONF_PASSWORD))
                    host = api.host
                    await api.get_system_info()
                except ValueError:
                    errors["host"] = "invalid_host"
                except AxeOSAuthError:
                    errors["base"] = "invalid_auth"
                except AxeOSApiError:
                    errors["base"] = "cannot_connect"
                except Exception:
                    errors["base"] = "unknown"
                else:
                    name = requested_name or host
                    # Abort if host already configured
                    self._async_abort_entries_match({CONF_HOST: host})
                    return self.async_create_entry(
                        title=name or host,
                        data={
                            CONF_HOST: host,
                            CONF_NAME: name,
                            "scan_interval": scan_interval,
                            **({CONF_PASSWORD: user_input[CONF_PASSWORD]} if user_input.get(CONF_PASSWORD) else {}),
                        },
                    )

        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_DATA_SCHEMA,
            errors=errors,
        )

    async def async_step_reauth(self, entry_data: dict[str, Any]) -> ConfigFlowResult:
        """Request new credentials."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None) -> ConfigFlowResult:
        return await self._async_password_form(
            self._get_reauth_entry(), "reauth_confirm", user_input
        )

    async def async_step_reconfigure(self, user_input=None) -> ConfigFlowResult:
        """Allow adding, changing or removing the miner password."""
        return await self._async_password_form(
            self._get_reconfigure_entry(), "reconfigure", user_input
        )

    async def _async_password_form(self, entry, step_id, user_input):
        errors = {}
        if user_input is not None:
            password = user_input.get(CONF_PASSWORD, "")
            try:
                api = AxeOSAPI(async_get_clientsession(self.hass), entry.data[CONF_HOST], password)
                await api.get_system_info()
            except AxeOSAuthError:
                errors["base"] = "invalid_auth"
            except AxeOSApiError:
                errors["base"] = "cannot_connect"
            else:
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_PASSWORD: password}
                )
        return self.async_show_form(
            step_id=step_id,
            data_schema=vol.Schema({vol.Optional(CONF_PASSWORD): PASSWORD_SELECTOR}),
            errors=errors,
        )


class AxeOSOptionsFlowHandler(config_entries.OptionsFlow):
    """Handle option flow, e.g. scan_interval, logging."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        """Initialize an options flow across supported HA versions."""
        self._config_entry = config_entry

    @property
    def config_entry(self) -> config_entries.ConfigEntry:
        """Return the config entry associated with this flow."""
        return self._config_entry

    async def async_step_init(self, user_input=None):
        """Manage the options."""
        options = self.config_entry.options or {}
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        data_schema = vol.Schema(
            {
                vol.Optional(
                    "scan_interval",
                    default=options.get("scan_interval", DEFAULT_SCAN_INTERVAL),
                ): SCAN_INTERVAL_SCHEMA,
                vol.Optional(
                    "logging_level",
                    default=options.get("logging_level", "info"),
                ): vol.In(["debug", "info", "warning", "error"]),
                vol.Optional(
                    "hide_temperature_sensors",
                    default=options.get("hide_temperature_sensors", False),
                ): bool,
            }
        )

        return self.async_show_form(step_id="init", data_schema=data_schema)
