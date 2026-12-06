"""Config flow for Dalibor Farny Nixie Clock integration."""
from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_EMAIL, CONF_HOST, CONF_PASSWORD
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.device_registry import format_mac

try:  # HA 2025.1+
    from homeassistant.helpers.service_info.dhcp import DhcpServiceInfo
except ImportError:  # pragma: no cover - older HA
    from homeassistant.components.dhcp import DhcpServiceInfo

from .api import (
    DaliborFarnyAPI,
    DaliborFarnyAPIError,
    DaliborFarnyAuthError,
    DaliborFarnyLocalAPI,
    normalize_host,
)
from .const import (
    CONF_CLOCK_ID,
    CONF_CONNECTION,
    CONNECTION_CLOUD,
    CONNECTION_LOCAL,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)

STEP_CLOUD_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_EMAIL): str,
        vol.Required(CONF_PASSWORD): str,
    }
)


class UnsupportedFirmware(Exception):
    """The clock answers, but has no local API (firmware older than 1.041)."""


class NixieClockConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Dalibor Farny Nixie Clock."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize the flow."""
        self._host: str | None = None
        self._info: dict[str, Any] = {}

    async def _async_get_info(self, host: str) -> dict[str, Any]:
        """Read /v1/info from the clock."""
        api = DaliborFarnyLocalAPI(async_get_clientsession(self.hass), host)
        try:
            info = await api.get_info()
        except DaliborFarnyAPIError as err:
            if err.status in (403, 404, 405):
                raise UnsupportedFirmware from err
            raise
        if not info.get("mac"):
            raise UnsupportedFirmware
        return info

    def _create_local_entry(self, host: str, info: dict[str, Any]) -> ConfigFlowResult:
        return self.async_create_entry(
            title=info.get("name") or info.get("hostname") or host,
            data={CONF_CONNECTION: CONNECTION_LOCAL, CONF_HOST: host},
        )

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Let the user choose between local and cloud connection."""
        return self.async_show_menu(
            step_id="user", menu_options=[CONNECTION_LOCAL, CONNECTION_CLOUD]
        )

    async def async_step_local(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Connect to the clock over the local API."""
        errors: dict[str, str] = {}

        if user_input is not None:
            host = normalize_host(user_input[CONF_HOST])
            try:
                info = await self._async_get_info(host)
            except UnsupportedFirmware:
                errors["base"] = "unsupported_firmware"
            except DaliborFarnyAPIError as err:
                _LOGGER.debug("Cannot connect to %s: %s", host, err)
                errors["base"] = "cannot_connect"
            except Exception:  # pylint: disable=broad-except
                _LOGGER.exception("Unexpected exception")
                errors["base"] = "unknown"
            else:
                await self.async_set_unique_id(format_mac(str(info["mac"])))
                self._abort_if_unique_id_configured(updates={CONF_HOST: host})
                return self._create_local_entry(host, info)

        schema = vol.Schema(
            {
                vol.Required(
                    CONF_HOST, default=(user_input or {}).get(CONF_HOST, "")
                ): str
            }
        )
        return self.async_show_form(step_id="local", data_schema=schema, errors=errors)

    async def async_step_dhcp(
        self, discovery_info: DhcpServiceInfo
    ) -> ConfigFlowResult:
        """Handle a clock found on the network by its DHCP hostname."""
        await self.async_set_unique_id(format_mac(discovery_info.macaddress))
        self._abort_if_unique_id_configured(updates={CONF_HOST: discovery_info.ip})

        try:
            self._info = await self._async_get_info(discovery_info.ip)
        except UnsupportedFirmware:
            return self.async_abort(reason="unsupported_firmware")
        except DaliborFarnyAPIError:
            return self.async_abort(reason="cannot_connect")

        self._host = discovery_info.ip
        self.context["title_placeholders"] = {
            "name": self._info.get("name") or discovery_info.hostname
        }
        return await self.async_step_discovery_confirm()

    async def async_step_discovery_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Confirm adding a discovered clock."""
        assert self._host is not None
        if user_input is not None:
            return self._create_local_entry(self._host, self._info)

        self._set_confirm_only()
        return self.async_show_form(
            step_id="discovery_confirm",
            description_placeholders={
                "name": self._info.get("name") or self._host,
                "host": self._host,
            },
        )

    async def async_step_cloud(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Connect through the Dalibor Farny cloud."""
        errors: dict[str, str] = {}

        if user_input is not None:
            api = DaliborFarnyAPI(
                session=async_get_clientsession(self.hass),
                email=user_input[CONF_EMAIL],
                password=user_input[CONF_PASSWORD],
            )
            try:
                await api.authenticate()
                clocks = await api.get_clocks()
            except DaliborFarnyAuthError:
                errors["base"] = "invalid_auth"
            except DaliborFarnyAPIError as err:
                _LOGGER.debug("Cannot connect to the cloud: %s", err)
                errors["base"] = "cannot_connect"
            except Exception:  # pylint: disable=broad-except
                _LOGGER.exception("Unexpected exception")
                errors["base"] = "unknown"
            else:
                if not clocks:
                    errors["base"] = "no_clocks"
                else:
                    clock = clocks[0]
                    await self.async_set_unique_id(clock["id"])
                    self._abort_if_unique_id_configured()
                    return self.async_create_entry(
                        title=clock.get("name", "Nixie Clock"),
                        data={
                            CONF_CONNECTION: CONNECTION_CLOUD,
                            CONF_EMAIL: user_input[CONF_EMAIL],
                            CONF_PASSWORD: user_input[CONF_PASSWORD],
                            CONF_CLOCK_ID: clock["id"],
                        },
                    )

        return self.async_show_form(
            step_id="cloud", data_schema=STEP_CLOUD_DATA_SCHEMA, errors=errors
        )
