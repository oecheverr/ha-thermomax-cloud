"""Heating switch (data point onoff1)."""

from __future__ import annotations

import asyncio
from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import ThermomaxConfigEntry, ThermomaxCoordinator
from .api import ThermomaxError, find_value
from .const import CODE_HEATING, CODE_MODE, CODE_UNIT, DEFAULT_ON_VALUE, DOMAIN


async def async_setup_entry(
    hass: HomeAssistant, entry: ThermomaxConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Add the heating switch."""
    async_add_entities([HeatingSwitch(entry.runtime_data, entry)])


class HeatingSwitch(CoordinatorEntity[ThermomaxCoordinator], SwitchEntity):
    """Turns the space heating on (all zones in use) or off."""

    _attr_has_entity_name = True
    _attr_translation_key = "heating"
    _attr_icon = "mdi:radiator"

    def __init__(self, coordinator: ThermomaxCoordinator, entry: ThermomaxConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.device_id}_{CODE_HEATING}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.device_id)},
            name=entry.title,
            manufacturer="Thermomax",
            model="Heat pump (cloud)",
        )
        self._pending: bool | None = None
        self._last_on_value: Any = DEFAULT_ON_VALUE

    def _value(self, code: str) -> Any:
        data = self.coordinator.data or {}
        val = find_value(data.get("item"), code)
        if val is None:
            val = find_value(data.get("detail"), code)
        return val

    @property
    def is_on(self) -> bool | None:
        if self._pending is not None:
            return self._pending
        val = self._value(CODE_HEATING)
        if val is None:
            return None
        if str(val).lower() in ("true", "false"):
            return str(val).lower() == "true"
        try:
            on = int(val) > 0
        except (TypeError, ValueError):
            return None
        if on:
            # Remember which zones were on (1, 2 or 3) to restore them later.
            self._last_on_value = int(val)
        return on

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {
            "heating_value": self._value(CODE_HEATING),
            "unit_on": self._value(CODE_UNIT),
            "mode": self._value(CODE_MODE),
        }

    async def _set(self, value: Any) -> None:
        try:
            await self.coordinator.api.control(
                self.coordinator.device_id, CODE_HEATING, value, self.coordinator.house_id
            )
        except ThermomaxError as err:
            raise HomeAssistantError(f"Thermomax cloud refused the command: {err}") from err
        self._pending = bool(int(value))
        self.async_write_ha_state()
        await asyncio.sleep(5)
        self._pending = None
        await self.coordinator.async_request_refresh()

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._set(self._last_on_value)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._set(0)
