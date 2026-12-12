"""Config flow for Thermomax Cloud."""

from __future__ import annotations

import logging
import re
from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.helpers.selector import SelectOptionDict, SelectSelector, SelectSelectorConfig

from . import make_api
from .api import ThermomaxApi, ThermomaxAuthError, ThermomaxError, encrypt_password
from .const import CONF_DEVICE_ID, CONF_DEVICE_KEY, CONF_ENC_PASSWORD, CONF_HOUSE_ID, DOMAIN, SERVICES

_LOGGER = logging.getLogger(__name__)
MANUAL = "__manual__"


def _device_label(dev: dict[str, Any]) -> str:
    name = dev.get("deviceName") or dev.get("name") or str(dev.get("deviceId"))
    house = dev.get("_houseName")
    return f"{name} ({house})" if house else name


class ThermomaxConfigFlow(ConfigFlow, domain=DOMAIN):
    """Ask for the Thermomax app account, then for the heat pump to control."""

    VERSION = 1

    def __init__(self) -> None:
        self._account = ""
        self._enc = ""
        self._api: ThermomaxApi | None = None
        self._devices: dict[str, dict[str, Any]] = {}

    async def _login(self, account: str, password: str) -> dict[str, str]:
        self._account = account.strip()
        self._enc = await self.hass.async_add_executor_job(encrypt_password, self._account, password)
        self._api = make_api(self.hass, self._account, self._enc)
        try:
            await self._api.login()
        except ThermomaxAuthError:
            return {"base": "invalid_auth"}
        except ThermomaxError:
            _LOGGER.exception("Thermomax: cannot connect")
            return {"base": "cannot_connect"}
        return {}

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Step 1: Thermomax app account."""
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = await self._login(user_input[CONF_USERNAME], user_input[CONF_PASSWORD])
            if not errors:
                assert self._api is not None
                try:
                    devices = await self._api.all_devices(SERVICES)
                except ThermomaxError:
                    _LOGGER.exception("Thermomax: cannot list devices")
                    devices = []
                self._devices = {str(d["deviceId"]): d for d in devices if d.get("deviceId")}
                if not self._devices:
                    return await self.async_step_manual()
                return await self.async_step_device()
        schema = vol.Schema({vol.Required(CONF_USERNAME): str, vol.Required(CONF_PASSWORD): str})
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    async def async_step_device(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Step 2: choose the heat pump among the ones the cloud lists."""
        if user_input is not None:
            choice = user_input[CONF_DEVICE_ID]
            if choice == MANUAL:
                return await self.async_step_manual()
            dev = self._devices[choice]
            return await self._create(choice, dev.get("houseId"), dev.get("deviceName") or dev.get("name"))
        options = [SelectOptionDict(value=k, label=_device_label(d)) for k, d in self._devices.items()]
        options.append(SelectOptionDict(value=MANUAL, label="Other: enter the device key / Otro: escribir la clave"))
        schema = vol.Schema(
            {vol.Required(CONF_DEVICE_ID): SelectSelector(SelectSelectorConfig(options=options))}
        )
        return self.async_show_form(step_id="device", data_schema=schema)

    async def async_step_manual(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Step 2b: find the heat pump by its WiFi module key (for shared homes)."""
        errors: dict[str, str] = {}
        if user_input is not None:
            key = re.sub(r"[^0-9A-Za-z]", "", user_input[CONF_DEVICE_KEY]).upper()
            assert self._api is not None
            try:
                found = await self._api.find_by_key(key)
            except ThermomaxAuthError:
                errors["base"] = "invalid_auth"
            except ThermomaxError:
                errors["base"] = "cannot_connect"
            else:
                if found is None:
                    errors["base"] = "device_not_found"
                else:
                    device_id, house_id = found
                    return await self._create(device_id, house_id, None)
        schema = vol.Schema({vol.Required(CONF_DEVICE_KEY): str})
        return self.async_show_form(step_id="manual", data_schema=schema, errors=errors)

    async def _create(self, device_id: str, house_id: Any, name: str | None) -> ConfigFlowResult:
        await self.async_set_unique_id(str(device_id))
        self._abort_if_unique_id_configured()
        return self.async_create_entry(
            title=name or "Thermomax",
            data={
                CONF_USERNAME: self._account,
                CONF_ENC_PASSWORD: self._enc,
                CONF_DEVICE_ID: str(device_id),
                CONF_HOUSE_ID: house_id,
            },
        )

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        """The password changed: ask for it again."""
        self._account = entry_data[CONF_USERNAME]
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Ask for the new password."""
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = await self._login(self._account, user_input[CONF_PASSWORD])
            if not errors:
                return self.async_update_reload_and_abort(
                    self._get_reauth_entry(), data_updates={CONF_ENC_PASSWORD: self._enc}
                )
        schema = vol.Schema({vol.Required(CONF_PASSWORD): str})
        return self.async_show_form(step_id="reauth_confirm", data_schema=schema, errors=errors)
