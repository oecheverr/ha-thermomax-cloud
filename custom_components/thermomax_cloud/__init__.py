"""Thermomax Cloud: turn the space heating of a Thermomax/Kosner heat pump on and off.

Uses the same cloud as the Thermomax app. Only the heating (onoff1) is
switched; the unit itself and the domestic hot water (onoff) are never touched.
"""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_USERNAME, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import ThermomaxApi, ThermomaxAuthError, ThermomaxError
from .const import CONF_DEVICE_ID, CONF_ENC_PASSWORD, CONF_HOUSE_ID, DOMAIN, SCAN_SECONDS, SERVICES

_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.SWITCH]

type ThermomaxConfigEntry = ConfigEntry[ThermomaxCoordinator]


def make_api(hass: HomeAssistant, account: str, enc_password: str) -> ThermomaxApi:
    """Create an API client with Home Assistant's language and time zone."""
    return ThermomaxApi(
        async_get_clientsession(hass),
        account,
        enc_password,
        language=(hass.config.language or "en").split("-")[0],
        time_zone=hass.config.time_zone or "Europe/Madrid",
    )


class ThermomaxCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Polls the cloud for the state of one heat pump."""

    def __init__(self, hass: HomeAssistant, api: ThermomaxApi, device_id: str, house_id: Any) -> None:
        super().__init__(hass, _LOGGER, name=DOMAIN, update_interval=timedelta(seconds=SCAN_SECONDS))
        self.api = api
        self.device_id = device_id
        self.house_id = house_id

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            item = None
            if self.house_id is not None:
                devices = await self.api.device_list(self.house_id, SERVICES)
                item = next((d for d in devices if str(d.get("deviceId")) == self.device_id), None)
            detail = await self.api.detail(self.device_id)
        except ThermomaxAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except ThermomaxError as err:
            raise UpdateFailed(str(err)) from err
        return {"item": item, "detail": detail}


async def async_setup_entry(hass: HomeAssistant, entry: ThermomaxConfigEntry) -> bool:
    """Set up Thermomax Cloud from a config entry."""
    api = make_api(hass, entry.data[CONF_USERNAME], entry.data[CONF_ENC_PASSWORD])
    coordinator = ThermomaxCoordinator(
        hass, api, str(entry.data[CONF_DEVICE_ID]), entry.data.get(CONF_HOUSE_ID)
    )
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ThermomaxConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
