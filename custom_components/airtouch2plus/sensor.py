"""Sensor platform for the AirTouch 2+ integration (console temperatures)."""
from __future__ import annotations

import logging
from datetime import timedelta

from airtouch2.at2plus import At2PlusClient, At2PlusGroup

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, UnitOfTemperature, UnitOfTime
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_time_interval

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up AirTouch 2+ sensors: connection uptime, zone dampers, consoles.

    Console temperatures arrive in the (unsolicited) 0x2B status, which may not
    have been received yet at setup, so sensors are added as consoles appear.
    """
    client: At2PlusClient = hass.data[DOMAIN][config_entry.entry_id]
    async_add_entities([AirTouchConnectionUptime(client)])
    async_add_entities(
        AirTouch2PlusZoneDamper(group) for group in client.groups_by_id.values()
    )
    added: set[int] = set()

    @callback
    def discover_consoles() -> None:
        new = [i for i in client.console_temperatures if i not in added]
        if not new:
            return
        added.update(new)
        async_add_entities(
            AirTouch2PlusConsoleTemperature(client, index) for index in new
        )

    discover_consoles()
    config_entry.async_on_unload(
        client.add_console_temperature_callback(discover_consoles)
    )


class AirTouch2PlusConsoleTemperature(SensorEntity):
    """The temperature reported by an AirTouch 2+ wall console."""

    _attr_should_poll = False
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, client: At2PlusClient, console_index: int) -> None:
        self._client = client
        self._index = console_index
        # Attach to the (first) AC device, matching the climate entity's device id.
        self._ac_id = next(iter(client.aircons_by_id))
        self._attr_unique_id = f"at2plus_console_{console_index}_temperature"
        self._attr_name = f"Console {console_index + 1} Temperature"

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(identifiers={(DOMAIN, f"at2plus_ac_{self._ac_id}")})

    @property
    def native_value(self) -> float | None:
        return self._client.console_temperatures.get(self._index)

    @property
    def available(self) -> bool:
        return self._client.connected and self._index in self._client.console_temperatures

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            self._client.add_console_temperature_callback(self.async_write_ha_state)
        )
        self.async_on_remove(
            self._client.add_connection_callback(self.async_write_ha_state)
        )

class AirTouch2PlusZoneDamper(SensorEntity):
    """A zone's damper opening, as a plain % that graphs in History (#11).

    Reads 0 while the zone is off: the app shows OFF and no air flows, even
    though the controller keeps the last damper setting.
    """

    _attr_should_poll = False
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:valve"

    def __init__(self, group: At2PlusGroup) -> None:
        self._group = group
        self._ac_id = next(iter(group._client.aircons_by_id))
        self._attr_unique_id = f"at2plus_group_{group.status.id}_damper"

    @property
    def name(self) -> str:
        zone = self._group.name if self._group.name is not None else f"Group {self._group.status.id}"
        return f"{zone} Damper"

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(identifiers={(DOMAIN, f"at2plus_ac_{self._ac_id}")})

    @property
    def native_value(self) -> int:
        return self._group.status.damp if self._group.is_on() else 0

    @property
    def available(self) -> bool:
        return self._group._client.connected

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self._group.add_callback(self.async_write_ha_state))
        self.async_on_remove(
            self._group._client.add_connection_callback(self.async_write_ha_state)
        )


class AirTouchConnectionUptime(SensorEntity):
    """Seconds elapsed on the currently established TCP session."""

    _attr_should_poll = False
    _attr_has_entity_name = True
    _attr_name = "TCP connection uptime"
    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.SECONDS
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, client: At2PlusClient) -> None:
        self._client = client
        self._ac_id = next(iter(client.aircons_by_id))
        self._attr_unique_id = f"at2plus_ac_{self._ac_id}_tcp_connection_uptime"

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(identifiers={(DOMAIN, f"at2plus_ac_{self._ac_id}")})

    @property
    def native_value(self) -> int:
        # Zero when offline; a new successful connection starts a new timer.
        return self._client.connection_uptime_seconds

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            self._client.add_connection_callback(self.async_write_ha_state)
        )
        # Recalculate the value locally each minute: no controller requests.
        self.async_on_remove(
            async_track_time_interval(
                self.hass, self._refresh_uptime, timedelta(minutes=1)
            )
        )

    @callback
    def _refresh_uptime(self, _now: object) -> None:
        self.async_write_ha_state()
